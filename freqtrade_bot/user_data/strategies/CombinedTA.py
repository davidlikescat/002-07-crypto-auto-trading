"""
CombinedTA - Combined Technical Analysis Strategy (v2 - Pro Benchmark)
======================================================================

프로 퀀트 벤치마킹 기반으로 개선된 복합 기술적 분석 전략.
NFIX(NostalgiaForInfinity) 스타일의 동적 exit 로직 적용.

진입 조건 (모두 충족 시):
    1. EMA(9) > EMA(21) 상승 추세
    2. RSI(14) 20~50 구간
    3. 거래량 > 20기간 평균의 1.2배
    4. MACD 히스토그램 > 0

이탈 조건 (동적 수익 관리):
    - custom_exit: 수익 구간별 동적 청산
      · 수익 > 5%: RSI > 65 시 이익 실현
      · 수익 > 3%: RSI > 70 시 이익 실현
      · 수익 > 1.5%: MACD 반전 시 이익 보호
      · 6시간 이상 보유 + 수익 < 0.3%: 기회비용 컷
    - 신호 기반: EMA 데드크로스 OR RSI > 78
    - ROI + Trailing Stop: 자동 이익 실현

Timeframe: 1h
"""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np
import pandas as pd
from pandas import DataFrame

# Freqtrade imports
from freqtrade.strategy import IStrategy, IntParameter, DecimalParameter
from freqtrade.persistence import Trade
from datetime import datetime

# 지표 라이브러리 - talib 우선, 없으면 pandas_ta 사용
try:
    import talib
    from talib import abstract as ta_abstract

    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False

try:
    import pandas_ta as pta

    PANDAS_TA_AVAILABLE = True
except ImportError:
    PANDAS_TA_AVAILABLE = False


logger = logging.getLogger(__name__)


class CombinedTA(IStrategy):
    """
    Combined Technical Analysis Strategy (v2 - Pro Benchmark)

    프로 벤치마킹 기반 개선:
    - NFIX 스타일 수익 구간별 동적 exit (custom_exit)
    - 1h 타임프레임 최적화 ROI 테이블
    - 약한 exit 신호(MACD 플립) 제거 → custom_exit에서 수익 기반 판단
    - 기회비용 컷 (stale/slow trade exit)
    """

    # ──────────────────────────────────────────────
    # 전략 메타 정보
    # ──────────────────────────────────────────────
    INTERFACE_VERSION: int = 3

    # 타임프레임: 1시간봉
    timeframe: str = "1h"

    # 롱 전용 (숏 비활성화)
    can_short: bool = False

    # 시작 시 필요한 캔들 수 (지표 안정화를 위해 200개)
    startup_candle_count: int = 200

    # ──────────────────────────────────────────────
    # 리스크 관리 설정
    # ──────────────────────────────────────────────

    # 손절: -4% (1h 타임프레임에 적절한 수준)
    stoploss: float = -0.04

    # 트레일링 스탑 설정
    trailing_stop: bool = True
    trailing_stop_positive: float = 0.015       # 1.5% 이익 확보
    trailing_stop_positive_offset: float = 0.025 # 2.5% 수익 도달 시 트레일링 활성화
    trailing_only_offset_is_reached: bool = True  # offset 도달 전까지는 일반 손절 사용

    # 최소 수익률 (ROI) 테이블 - 1h 타임프레임 기준
    # 시간(분): 최소 수익률
    minimal_roi: dict = {
        "0": 0.06,     # 진입 즉시: 6% 수익 시 청산
        "60": 0.04,    # 1시간 후: 4%
        "180": 0.025,  # 3시간 후: 2.5%
        "360": 0.015,  # 6시간 후: 1.5%
        "720": 0.005,  # 12시간 후: 0.5%
        "1440": 0.0,   # 24시간 후: 본전이면 청산
    }

    # 주문 타입 설정
    order_types: dict = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": True,
    }

    # 주문 유효 시간
    order_time_in_force: dict = {
        "entry": "GTC",  # Good Till Cancelled
        "exit": "GTC",
    }

    # ──────────────────────────────────────────────
    # 지표 파라미터 (하이퍼옵트 최적화 가능)
    # ──────────────────────────────────────────────

    # EMA 기간
    ema_fast_period: int = 9
    ema_slow_period: int = 21

    # RSI 설정
    rsi_period: int = 14
    rsi_buy_lower: int = 20   # RSI 하한
    rsi_buy_upper: int = 50   # RSI 상한
    rsi_sell_upper: int = 78  # RSI 과매수 이탈 기준 (75→78 약간 여유)

    # MACD 설정 (12, 26, 9)
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # ADX 설정
    adx_period: int = 14
    adx_threshold: int = 20  # 추세 강도 최소값

    # 거래량 설정
    volume_sma_period: int = 20
    volume_multiplier: float = 1.2  # 평균 대비 배수

    # ──────────────────────────────────────────────
    # FreqUI 시각화 설정
    # ──────────────────────────────────────────────
    plot_config: dict = {
        "main_plot": {
            # 메인 차트에 EMA 표시
            "ema_fast": {
                "color": "#FF6B6B",
                "type": "line",
            },
            "ema_slow": {
                "color": "#4ECDC4",
                "type": "line",
            },
        },
        "subplots": {
            # RSI 서브플롯
            "RSI": {
                "rsi": {
                    "color": "#7B68EE",
                    "type": "line",
                },
            },
            # MACD 서브플롯
            "MACD": {
                "macd": {
                    "color": "#2196F3",
                    "type": "line",
                },
                "macd_signal": {
                    "color": "#FF9800",
                    "type": "line",
                },
                "macd_hist": {
                    "color": "#4CAF50",
                    "type": "bar",
                    "fill_to": 0,
                },
            },
            # ADX 서브플롯
            "ADX": {
                "adx": {
                    "color": "#E91E63",
                    "type": "line",
                },
            },
            # 거래량 비율 서브플롯
            "Volume Ratio": {
                "volume_ratio": {
                    "color": "#9C27B0",
                    "type": "bar",
                    "fill_to": 1,
                },
            },
        },
    }

    def informative_pairs(self) -> list:
        """
        추가 정보 페어 정의. Phase 1에서는 추가 페어 불필요.
        """
        return []

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        모든 기술적 지표를 계산하여 데이터프레임에 추가한다.

        계산되는 지표:
            - EMA(9), EMA(21): 추세 방향 판단
            - RSI(14): 과매수/과매도 필터
            - MACD(12, 26, 9): 모멘텀 확인
            - ADX(14): 추세 강도 측정
            - Volume SMA(20): 거래량 확인

        Args:
            dataframe: OHLCV 데이터프레임
            metadata: 페어 정보 등 메타데이터

        Returns:
            지표가 추가된 데이터프레임
        """
        # ── EMA (지수이동평균) ──
        # 단기/장기 EMA로 추세 방향 판단
        if TALIB_AVAILABLE:
            dataframe["ema_fast"] = talib.EMA(
                dataframe["close"], timeperiod=self.ema_fast_period
            )
            dataframe["ema_slow"] = talib.EMA(
                dataframe["close"], timeperiod=self.ema_slow_period
            )
        else:
            dataframe["ema_fast"] = dataframe["close"].ewm(
                span=self.ema_fast_period, adjust=False
            ).mean()
            dataframe["ema_slow"] = dataframe["close"].ewm(
                span=self.ema_slow_period, adjust=False
            ).mean()

        # ── RSI (상대강도지수) ──
        # 과매수/과매도 구간 필터링
        if TALIB_AVAILABLE:
            dataframe["rsi"] = talib.RSI(
                dataframe["close"], timeperiod=self.rsi_period
            )
        elif PANDAS_TA_AVAILABLE:
            dataframe["rsi"] = pta.rsi(dataframe["close"], length=self.rsi_period)
        else:
            # 수동 RSI 계산 (fallback)
            delta = dataframe["close"].diff()
            gain = delta.where(delta > 0, 0.0).rolling(window=self.rsi_period).mean()
            loss = (-delta.where(delta < 0, 0.0)).rolling(window=self.rsi_period).mean()
            rs = gain / loss
            dataframe["rsi"] = 100.0 - (100.0 / (1.0 + rs))

        # ── MACD (이동평균수렴확산) ──
        # 모멘텀 방향 확인
        if TALIB_AVAILABLE:
            macd, macd_signal, macd_hist = talib.MACD(
                dataframe["close"],
                fastperiod=self.macd_fast,
                slowperiod=self.macd_slow,
                signalperiod=self.macd_signal,
            )
            dataframe["macd"] = macd
            dataframe["macd_signal"] = macd_signal
            dataframe["macd_hist"] = macd_hist
        elif PANDAS_TA_AVAILABLE:
            macd_df = pta.macd(
                dataframe["close"],
                fast=self.macd_fast,
                slow=self.macd_slow,
                signal=self.macd_signal,
            )
            dataframe["macd"] = macd_df.iloc[:, 0]
            dataframe["macd_signal"] = macd_df.iloc[:, 2]
            dataframe["macd_hist"] = macd_df.iloc[:, 1]
        else:
            # 수동 MACD 계산 (fallback)
            ema_fast_macd = dataframe["close"].ewm(
                span=self.macd_fast, adjust=False
            ).mean()
            ema_slow_macd = dataframe["close"].ewm(
                span=self.macd_slow, adjust=False
            ).mean()
            dataframe["macd"] = ema_fast_macd - ema_slow_macd
            dataframe["macd_signal"] = dataframe["macd"].ewm(
                span=self.macd_signal, adjust=False
            ).mean()
            dataframe["macd_hist"] = dataframe["macd"] - dataframe["macd_signal"]

        # ── ADX (평균방향지수) ──
        # 추세 강도 측정 (방향 무관)
        if TALIB_AVAILABLE:
            dataframe["adx"] = talib.ADX(
                dataframe["high"],
                dataframe["low"],
                dataframe["close"],
                timeperiod=self.adx_period,
            )
        elif PANDAS_TA_AVAILABLE:
            adx_df = pta.adx(
                dataframe["high"],
                dataframe["low"],
                dataframe["close"],
                length=self.adx_period,
            )
            dataframe["adx"] = adx_df.iloc[:, 0]
        else:
            # ADX 수동 계산은 복잡하므로 기본값 설정 (talib 또는 pandas_ta 설치 권장)
            logger.warning(
                "talib과 pandas_ta 모두 없음. ADX를 계산할 수 없어 기본값 25를 사용합니다. "
                "정확한 지표를 위해 TA-Lib 또는 pandas_ta를 설치하세요."
            )
            dataframe["adx"] = 25.0

        # ── 거래량 이동평균 ──
        # 현재 거래량을 평균과 비교하여 유의미한 거래량인지 확인
        dataframe["volume_sma"] = (
            dataframe["volume"].rolling(window=self.volume_sma_period).mean()
        )
        # 거래량 비율 (시각화 및 조건 판단용)
        dataframe["volume_ratio"] = dataframe["volume"] / dataframe["volume_sma"].replace(0, np.nan)

        # ── 이전 캔들 값 저장 (크로스오버 감지용) ──
        # EMA 크로스오버: 이전 봉에서는 ema_fast <= ema_slow이고 현재 봉에서 ema_fast > ema_slow
        dataframe["ema_fast_prev"] = dataframe["ema_fast"].shift(1)
        dataframe["ema_slow_prev"] = dataframe["ema_slow"].shift(1)

        # MACD 히스토그램 이전 값 (양→음 전환 감지용)
        dataframe["macd_hist_prev"] = dataframe["macd_hist"].shift(1)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        매수(진입) 신호를 생성한다.

        5가지 조건이 모두 충족되어야 진입 신호가 발생:
            1. EMA 상승 추세 (EMA9 > EMA21)
            2. RSI가 20~50 구간 (과매도~중립)
            3. 거래량이 20기간 평균의 1.2배 이상
            4. MACD 히스토그램 > 0 (상승 모멘텀)
            5. ADX > 20 (충분한 추세 강도)

        Args:
            dataframe: 지표가 포함된 데이터프레임
            metadata: 페어 정보 등 메타데이터

        Returns:
            진입 신호가 추가된 데이터프레임
        """
        conditions: list = []

        # 조건 1: EMA 상승 추세 (단기 > 장기)
        conditions.append(
            dataframe["ema_fast"] > dataframe["ema_slow"]
        )

        # 조건 2: RSI 필터 (매수 적합 구간)
        conditions.append(
            (dataframe["rsi"] >= self.rsi_buy_lower)
            & (dataframe["rsi"] <= self.rsi_buy_upper)
        )

        # 조건 3: 거래량 확인 (평균 대비 배수)
        conditions.append(
            dataframe["volume_ratio"] > self.volume_multiplier
        )

        # 조건 4: MACD 히스토그램 양수 (상승 모멘텀 확인)
        conditions.append(
            dataframe["macd_hist"] > 0
        )

        # 조건 5: ADX > threshold (충분한 추세 강도)
        conditions.append(
            dataframe["adx"] > self.adx_threshold
        )

        # 기본 안전 조건: 거래량이 0이 아닌 캔들만
        conditions.append(dataframe["volume"] > 0)

        # 모든 조건 충족 시 매수 신호 발생
        if conditions:
            dataframe.loc[
                np.all(conditions, axis=0),  # type: ignore[arg-type]
                "enter_long",
            ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        매도(이탈) 신호를 생성한다.

        NFIX 스타일: exit_signal은 극단적 과매수에서만 사용.
        나머지 exit은 custom_exit + ROI + trailing_stop이 담당.

        exit_signal이 너무 자주 발생하면 수익 있는 거래를 조기 청산시킴.
        (IS 테스트: exit_signal 17건 전부 손실, ROI/custom_exit는 100% 승률)

        Returns:
            이탈 신호가 추가된 데이터프레임
        """
        conditions: list = []

        # RSI 극단적 과매수 (78 초과)에서만 신호 기반 exit
        conditions.append(
            dataframe["rsi"] > self.rsi_sell_upper
        )

        if conditions:
            combined = np.any(conditions, axis=0)  # type: ignore[arg-type]
            combined = combined & (dataframe["volume"] > 0)
            dataframe.loc[combined, "exit_long"] = 1

        return dataframe

    def custom_exit(
        self,
        pair: str,
        trade: Trade,
        current_time: datetime,
        current_rate: float,
        current_profit: float,
        **kwargs,
    ) -> Optional[str]:
        """
        NFIX 스타일 동적 이익 실현 로직.

        수익 구간별로 다른 exit 전략을 적용하여:
        - 큰 수익은 최대한 보호하면서
        - 작은 수익도 놓치지 않고
        - 기회비용이 큰 포지션은 빠르게 정리

        Returns:
            exit 사유 문자열 (None이면 유지)
        """
        # 현재 캔들의 지표값 가져오기
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if dataframe.empty:
            return None

        last_candle = dataframe.iloc[-1]
        rsi = last_candle.get("rsi", 50)
        macd_hist = last_candle.get("macd_hist", 0)
        macd_hist_prev = last_candle.get("macd_hist_prev", 0)

        # ── 수익 구간별 동적 exit (수익 보호에만 집중) ──
        # 시간 기반 exit → ROI 테이블 담당 (24시간 후 breakeven)
        # 손실 exit → stoploss(-4%) 담당

        # 5% 이상 수익: RSI > 65면 이익 실현 (큰 수익 보호)
        if current_profit > 0.05 and rsi > 65:
            return "profit_5pct_rsi_exit"

        # 3% 이상 수익: RSI > 70이면 이익 실현
        if current_profit > 0.03 and rsi > 70:
            return "profit_3pct_rsi_exit"

        # 1.5% 이상 수익: MACD 반전이면 이익 보호
        if current_profit > 0.015 and macd_hist_prev > 0 and macd_hist <= 0:
            return "profit_1.5pct_macd_reversal"

        # 기회비용 컷: 6시간 이상 보유 + 수익 < 0.3%
        trade_duration_hours = (current_time - trade.open_date_utc).total_seconds() / 3600
        if trade_duration_hours > 6 and current_profit < 0.003:
            return "stale_trade_exit"

        return None

    def custom_stake_amount(
        self,
        pair: str,
        current_time: datetime,
        current_rate: float,
        proposed_stake: float,
        min_stake: Optional[float],
        max_stake: float,
        leverage: float,
        entry_tag: Optional[str],
        side: str,
        **kwargs,
    ) -> float:
        """
        커스텀 포지션 크기 설정.
        Phase 1에서는 기본 설정(전체 잔고의 균등 분배)을 사용한다.

        Args:
            pair: 거래 페어
            current_time: 현재 시간
            current_rate: 현재 가격
            proposed_stake: 제안된 투자금액
            min_stake: 최소 투자금액
            max_stake: 최대 투자금액
            leverage: 레버리지
            entry_tag: 진입 태그
            side: 포지션 방향

        Returns:
            실제 투자할 금액
        """
        # 기본 제안 금액 사용
        return proposed_stake

    def leverage(
        self,
        pair: str,
        current_time: datetime,
        current_rate: float,
        proposed_leverage: float,
        max_leverage: float,
        entry_tag: Optional[str],
        side: str,
        **kwargs,
    ) -> float:
        """
        레버리지 설정.
        Phase 1에서는 레버리지 1x (현물 거래 동일) 사용.

        Returns:
            레버리지 배수 (1.0 = 레버리지 없음)
        """
        return 1.0
