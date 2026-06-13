"""
Phase 2: Adaptive Grid Trading with ADX Filter

ADX 기반 시장 레짐 감지를 결합한 적응형 그리드 트레이딩 전략.
- ADX <= 25 (횡보장): 평균회귀/그리드 매수
- ADX > 25 (추세장): 추세추종 매수만 허용

핵심 설계:
- use_exit_signal = False: populate_exit_trend의 시그널은 무시
- 모든 exit 로직은 custom_exit + custom_stoploss에서 enter_tag 기반으로 처리
- 이를 통해 grid_buy는 grid exit만, trend_buy는 trend exit만 적용됨
"""

from datetime import datetime
from typing import Optional

import numpy as np
from pandas import DataFrame

# talib 우선, 없으면 pandas_ta fallback
try:
    import talib.abstract as ta
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False

try:
    import pandas_ta as pta
    PANDAS_TA_AVAILABLE = True
except ImportError:
    PANDAS_TA_AVAILABLE = False

import logging

from freqtrade.persistence import Trade
from freqtrade.strategy import (
    DecimalParameter,
    IntParameter,
    IStrategy,
)

logger = logging.getLogger(__name__)


class AdaptiveGrid(IStrategy):
    """
    Adaptive Grid Trading Strategy with ADX Filter.

    시장 상태(ADX)에 따라 그리드 모드와 추세 모드를 자동 전환하는 전략.

    - Grid Mode (ADX <= 25): 볼린저밴드 하단 + RSI 과매도 + 거래량 스파이크 + EMA55 위
    - Trend Mode (ADX > 25): 트리플 EMA 정렬 + RSI 모멘텀 + MACD 양전환

    핵심: use_exit_signal=False → 모든 exit은 custom_exit/custom_stoploss에서
    enter_tag 기반으로 처리하여 cross-mode exit 문제를 완전 방지.
    """

    # ──────────────────────────────────────────────
    # 전략 기본 설정
    # ──────────────────────────────────────────────
    INTERFACE_VERSION: int = 3

    timeframe: str = "5m"
    startup_candle_count: int = 200

    # FIX: exit signal 비활성화 → cross-mode exit 문제 해결
    # 모든 exit 로직은 custom_exit + custom_stoploss에서 처리
    use_exit_signal: bool = False

    # 기본 스탑로스 (custom_stoploss에서 오버라이드)
    stoploss: float = -0.05
    use_custom_stoploss: bool = True

    # ROI 테이블 (custom_exit과 함께 작동)
    minimal_roi: dict = {
        "0": 0.08,
        "60": 0.04,
        "180": 0.02,
        "360": 0.01,
    }

    # 동시 오픈 포지션 수
    max_open_trades: int = 6

    # 주문 타입 설정
    order_types: dict = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": True,
    }

    # 주문 유효시간
    order_time_in_force: dict = {
        "entry": "GTC",
        "exit": "GTC",
    }

    # ──────────────────────────────────────────────
    # 하이퍼파라미터 (최적화 가능)
    # ──────────────────────────────────────────────

    # ADX 레짐 전환 임계값
    adx_threshold = IntParameter(20, 30, default=25, space="buy", optimize=True)

    # Grid Mode 파라미터
    grid_rsi_oversold = IntParameter(20, 35, default=30, space="buy", optimize=True)
    grid_rsi_overbought = IntParameter(55, 70, default=60, space="sell", optimize=True)
    grid_volume_multiplier = DecimalParameter(1.2, 2.0, default=1.5, decimals=1, space="buy", optimize=True)
    grid_tp_pct = DecimalParameter(0.015, 0.035, default=0.02, decimals=3, space="sell", optimize=True)
    grid_sl_pct = DecimalParameter(0.03, 0.05, default=0.035, decimals=3, space="sell", optimize=True)

    # Trend Mode 파라미터
    trend_rsi_low = IntParameter(40, 55, default=45, space="buy", optimize=True)
    trend_rsi_high = IntParameter(60, 70, default=65, space="buy", optimize=True)
    trend_rsi_exit = IntParameter(70, 80, default=75, space="sell", optimize=True)
    trend_sl_atr_mult = DecimalParameter(2.0, 4.0, default=3.0, decimals=1, space="sell", optimize=True)

    # ──────────────────────────────────────────────
    # FreqUI 차트 설정
    # ──────────────────────────────────────────────
    plot_config: dict = {
        "main_plot": {
            "bb_lowerband": {"color": "#1E90FF", "type": "line"},
            "bb_middleband": {"color": "#FF8C00", "type": "line"},
            "bb_upperband": {"color": "#1E90FF", "type": "line"},
            "ema9": {"color": "#00FF00", "type": "line"},
            "ema21": {"color": "#FFD700", "type": "line"},
            "ema55": {"color": "#FF4500", "type": "line"},
        },
        "subplots": {
            "RSI": {
                "rsi": {"color": "#7B68EE", "type": "line"},
            },
            "ADX": {
                "adx": {"color": "#FF6347", "type": "line"},
            },
            "MACD": {
                "macd": {"color": "#4169E1", "type": "line"},
                "macdsignal": {"color": "#FF8C00", "type": "line"},
                "macdhist": {"color": "#808080", "type": "bar", "fill_to": 0},
            },
            "Volume Ratio": {
                "volume_ratio": {"color": "#20B2AA", "type": "line"},
            },
        },
    }

    def informative_pairs(self) -> list:
        """추가 페어/타임프레임 불필요."""
        return []

    # ──────────────────────────────────────────────
    # 지표 계산
    # ──────────────────────────────────────────────
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        모든 기술 지표를 계산한다.

        포함 지표:
        - Bollinger Bands (20, 2)
        - RSI (14)
        - EMA (9, 21, 55)
        - MACD (12, 26, 9)
        - ADX (14)
        - ATR (14)
        - Volume SMA (20)
        """

        if TALIB_AVAILABLE:
            # ── 볼린저 밴드 (20, 2) ──
            bollinger = ta.BBANDS(dataframe, timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0)
            dataframe["bb_lowerband"] = bollinger["lowerband"]
            dataframe["bb_middleband"] = bollinger["middleband"]
            dataframe["bb_upperband"] = bollinger["upperband"]

            # ── RSI (14) ──
            dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)

            # ── EMA (9, 21, 55) ──
            dataframe["ema9"] = ta.EMA(dataframe, timeperiod=9)
            dataframe["ema21"] = ta.EMA(dataframe, timeperiod=21)
            dataframe["ema55"] = ta.EMA(dataframe, timeperiod=55)

            # ── MACD (12, 26, 9) ──
            macd = ta.MACD(dataframe, fastperiod=12, slowperiod=26, signalperiod=9)
            dataframe["macd"] = macd["macd"]
            dataframe["macdsignal"] = macd["macdsignal"]
            dataframe["macdhist"] = macd["macdhist"]

            # ── ADX (14) ──
            dataframe["adx"] = ta.ADX(dataframe, timeperiod=14)

            # ── ATR (14) ──
            dataframe["atr"] = ta.ATR(dataframe, timeperiod=14)

            # ── 거래량 SMA (20) ──
            dataframe["volume_sma20"] = ta.SMA(dataframe["volume"], timeperiod=20)

        elif PANDAS_TA_AVAILABLE:
            # pandas_ta fallback
            bb = pta.bbands(dataframe["close"], length=20, std=2.0)
            dataframe["bb_lowerband"] = bb.iloc[:, 0]
            dataframe["bb_middleband"] = bb.iloc[:, 1]
            dataframe["bb_upperband"] = bb.iloc[:, 2]

            dataframe["rsi"] = pta.rsi(dataframe["close"], length=14)

            dataframe["ema9"] = pta.ema(dataframe["close"], length=9)
            dataframe["ema21"] = pta.ema(dataframe["close"], length=21)
            dataframe["ema55"] = pta.ema(dataframe["close"], length=55)

            macd_df = pta.macd(dataframe["close"], fast=12, slow=26, signal=9)
            dataframe["macd"] = macd_df.iloc[:, 0]
            dataframe["macdhist"] = macd_df.iloc[:, 1]
            dataframe["macdsignal"] = macd_df.iloc[:, 2]

            adx_df = pta.adx(dataframe["high"], dataframe["low"], dataframe["close"], length=14)
            dataframe["adx"] = adx_df.iloc[:, 0]

            atr_df = pta.atr(dataframe["high"], dataframe["low"], dataframe["close"], length=14)
            dataframe["atr"] = atr_df

            dataframe["volume_sma20"] = dataframe["volume"].rolling(window=20).mean()

        else:
            logger.error(
                "talib과 pandas_ta 모두 없음. AdaptiveGrid 전략을 사용할 수 없습니다. "
                "TA-Lib 또는 pandas_ta를 설치하세요."
            )
            raise ImportError("AdaptiveGrid requires talib or pandas_ta")

        # ── 거래량 비율 (0 나눗셈 방어) ──
        dataframe["volume_ratio"] = dataframe["volume"] / dataframe["volume_sma20"].replace(0, np.nan)

        return dataframe

    # ──────────────────────────────────────────────
    # 매수 시그널
    # ──────────────────────────────────────────────
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        매수 조건을 설정한다.

        Grid Mode (ADX <= threshold):
          - 가격이 볼린저밴드 하단 아래로 터치
          - RSI < 30 (과매도, 더 보수적)
          - 거래량 > 평균의 1.5배 (강한 반전 신호)
          - 가격이 EMA55 위 (하락장 필터 - 하락 중 매수 방지)

        Trend Mode (ADX > threshold):
          - 트리플 EMA 정렬: EMA9 > EMA21 > EMA55
          - RSI 45~65 (모멘텀 존, 과열 아님)
          - MACD 히스토그램 > 0
          - MACD 히스토그램 증가 중 (모멘텀 가속)
        """
        conditions_grid = []
        conditions_trend = []

        # ── 공통: NaN 방어 ──
        not_nan = (
            dataframe["adx"].notna()
            & dataframe["rsi"].notna()
            & dataframe["bb_lowerband"].notna()
            & dataframe["ema55"].notna()
            & dataframe["volume_sma20"].notna()
            & (dataframe["volume"] > 0)
        )

        # ── Grid Mode 조건 (횡보장: ADX <= threshold) ──
        is_sideways = dataframe["adx"] <= self.adx_threshold.value

        # 볼린저밴드 하단 터치 (종가가 하단밴드 이하)
        bb_lower_touch = dataframe["close"] <= dataframe["bb_lowerband"]

        # RSI 과매도 (더 보수적으로 30 이하)
        rsi_oversold = dataframe["rsi"] < self.grid_rsi_oversold.value

        # 거래량 스파이크 (평균 대비 1.5배 이상으로 상향)
        volume_spike = dataframe["volume_ratio"] > self.grid_volume_multiplier.value

        # FIX: 하락장 필터 - 가격이 EMA55 위에 있어야 함 (falling knife 방지)
        above_ema55 = dataframe["close"] > dataframe["ema55"]

        conditions_grid.append(
            not_nan & is_sideways & bb_lower_touch & rsi_oversold & volume_spike & above_ema55
        )

        # ── Trend Mode 조건 (추세장: ADX > threshold) ──
        is_trending = dataframe["adx"] > self.adx_threshold.value

        # 트리플 EMA 정렬: EMA9 > EMA21 > EMA55 (상승 추세 확인)
        ema_aligned = (dataframe["ema9"] > dataframe["ema21"]) & (dataframe["ema21"] > dataframe["ema55"])

        # RSI 모멘텀 존 (과열되지 않은 상승 모멘텀)
        rsi_momentum = (dataframe["rsi"] > self.trend_rsi_low.value) & (
            dataframe["rsi"] < self.trend_rsi_high.value
        )

        # MACD 히스토그램 양수 + 증가 중 (모멘텀 가속 확인)
        macd_positive = dataframe["macdhist"] > 0
        macd_increasing = dataframe["macdhist"] > dataframe["macdhist"].shift(1)

        conditions_trend.append(
            not_nan & is_trending & ema_aligned & rsi_momentum & macd_positive & macd_increasing
        )

        # ── 시그널 적용 ──
        dataframe.loc[:, "enter_long"] = 0
        dataframe.loc[:, "enter_tag"] = ""

        # Grid 매수 시그널
        if conditions_grid:
            grid_mask = conditions_grid[0]
            dataframe.loc[grid_mask, "enter_long"] = 1
            dataframe.loc[grid_mask, "enter_tag"] = "grid_buy"

        # Trend 매수 시그널 (grid와 겹치면 trend가 우선)
        if conditions_trend:
            trend_mask = conditions_trend[0]
            dataframe.loc[trend_mask, "enter_long"] = 1
            dataframe.loc[trend_mask, "enter_tag"] = "trend_buy"

        return dataframe

    # ──────────────────────────────────────────────
    # 매도 시그널
    # ──────────────────────────────────────────────
    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        use_exit_signal = False이므로 이 메서드의 시그널은 무시됨.
        모든 exit 로직은 custom_exit()와 custom_stoploss()에서 enter_tag 기반으로 처리.
        이를 통해 grid_buy 거래가 trend_exit에 의해 청산되는 cross-mode exit 문제를 방지.
        """
        dataframe.loc[:, "exit_long"] = 0
        dataframe.loc[:, "exit_tag"] = ""
        return dataframe

    # ──────────────────────────────────────────────
    # 커스텀 매도 로직
    # ──────────────────────────────────────────────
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
        진입 모드(grid/trend)에 따라 차별화된 매도 로직을 적용한다.
        use_exit_signal=False이므로 이 메서드가 유일한 시그널 기반 exit 경로.

        Grid 진입:
          - 볼린저 중간밴드 도달 + RSI 과매수 → 평균회귀 완료
          - 목표 수익률 도달 → 즉시 익절
          - 시간 기반 ROI → 오래 보유 시 낮은 수익에도 exit
        Trend 진입:
          - EMA 데드크로스 + MACD 음전환 → 추세 전환 확인
          - RSI 과열 → 모멘텀 소진
          - 시간 기반 exit + custom_stoploss ATR 트레일링 보조
        """
        enter_tag = trade.enter_tag or ""
        trade_duration_minutes = (current_time - trade.open_date_utc).total_seconds() / 60

        # 현재 캔들 데이터 가져오기
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 1:
            return None
        last_candle = dataframe.iloc[-1]

        # ── Grid 진입 매도 ──
        if "grid_buy" in enter_tag:
            tp_pct = self.grid_tp_pct.value

            # 1. 목표 수익률 도달 시 즉시 익절
            if current_profit >= tp_pct:
                return f"grid_tp_{current_profit:.1%}"

            # 2. 볼린저 중간밴드 도달 + RSI 과매수 (평균회귀 완료)
            bb_mid = last_candle.get("bb_middleband", 0)
            rsi = last_candle.get("rsi", 50)
            if bb_mid > 0 and current_rate >= bb_mid and rsi > self.grid_rsi_overbought.value:
                if current_profit > 0:
                    return "grid_bb_middle_exit"

            # 3. 시간 기반 ROI (오래 보유할수록 낮은 수익에도 매도)
            if trade_duration_minutes > 180 and current_profit >= 0.003:
                return "grid_time_exit_180m"
            if trade_duration_minutes > 90 and current_profit >= 0.01:
                return "grid_time_exit_90m"

            # 4. 너무 오래 보유 시 본전이라도 탈출 (6시간)
            if trade_duration_minutes > 360 and current_profit >= 0:
                return "grid_stale_exit"

        # ── Trend 진입 매도 ──
        elif "trend_buy" in enter_tag:
            ema9 = last_candle.get("ema9", 0)
            ema21 = last_candle.get("ema21", 0)
            macdhist = last_candle.get("macdhist", 0)
            rsi = last_candle.get("rsi", 50)

            # 1. EMA 데드크로스 + MACD 음전환 (추세 전환 확인)
            if ema9 > 0 and ema21 > 0 and ema9 < ema21 and macdhist < 0:
                if current_profit > 0:
                    return "trend_reversal_exit"
                # 손실 중이면 즉시 탈출 (추세 전환 확인됨)
                if trade_duration_minutes > 30:
                    return "trend_reversal_exit_loss"

            # 2. RSI 과열 (모멘텀 소진)
            if rsi > self.trend_rsi_exit.value and current_profit > 0.005:
                return "trend_rsi_overbought_exit"

            # 3. 시간 기반 exit (4시간 후 최소 수익)
            if trade_duration_minutes > 240 and current_profit >= 0.005:
                return "trend_time_exit_240m"

            # 4. 12시간 이상 손실 중이면 손절 (빠른 손절)
            if trade_duration_minutes > 720 and current_profit < 0:
                return "trend_time_stop_loss"

            # 5. 장기 보유 탈출 (8시간 후 본전)
            if trade_duration_minutes > 480 and current_profit >= 0:
                return "trend_stale_exit"

        return None

    # ──────────────────────────────────────────────
    # 커스텀 스탑로스
    # ──────────────────────────────────────────────
    def custom_stoploss(
        self,
        pair: str,
        trade: Trade,
        current_time: datetime,
        current_rate: float,
        current_profit: float,
        after_fill: bool,
        **kwargs,
    ) -> float:
        """
        진입 모드에 따라 다른 스탑로스를 적용한다.

        중요: custom_stoploss 리턴값은 current_rate 기준이므로,
        고정값(-0.05)을 리턴하면 가격 상승 시 암묵적 trailing이 발생.
        진정한 고정 스탑로스를 위해 entry_price 기준으로 역산해야 함.

        Grid 진입: entry 기준 고정 3.5% 스탑
        Trend 진입:
          - 수익 < 3%: entry 기준 고정 5% 스탑 (trailing 없음)
          - 수익 >= 3%: 수익의 50% 보호 트레일링 (수익 잠금)
        """
        enter_tag = trade.enter_tag or ""

        if current_rate <= 0:
            return self.stoploss

        # ── Grid 모드: entry 기준 고정 3.5% 스탑 ──
        if "grid_buy" in enter_tag:
            # entry 기준 고정 스탑로스 (trailing 방지)
            sl_price = trade.open_rate * (1 - self.grid_sl_pct.value)
            return (sl_price / current_rate) - 1

        # ── Trend 모드: 고정 5% + 조건부 트레일링 ──
        if "trend_buy" in enter_tag:
            # 기본: entry 기준 고정 5% 스탑 (암묵적 trailing 방지)
            fixed_sl_price = trade.open_rate * 0.95

            if current_profit >= 0.03:
                # 수익 3% 이상: 수익의 50%를 보호하는 트레일링
                # 3% 수익 → 스탑 +1.5%, 5% 수익 → 스탑 +2.5%
                trail_sl_price = trade.open_rate * (1 + current_profit * 0.5)
                desired_sl_price = max(fixed_sl_price, trail_sl_price)
            else:
                desired_sl_price = fixed_sl_price

            return (desired_sl_price / current_rate) - 1

        # ── 기본 스탑로스: entry 기준 고정 5% ──
        sl_price = trade.open_rate * 0.95
        return (sl_price / current_rate) - 1

    # ──────────────────────────────────────────────
    # 레버리지 설정 (선물 거래 시)
    # ──────────────────────────────────────────────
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
        레버리지를 보수적으로 설정한다.
        Grid 모드: 1x (레버리지 없음, 안전한 횡보장 트레이딩)
        Trend 모드: 최대 2x (추세 확인 후에만 소폭 레버리지)
        """
        if entry_tag and "trend_buy" in entry_tag:
            return min(2.0, max_leverage)
        return 1.0

    # ──────────────────────────────────────────────
    # 포지션 사이즈 조정
    # ──────────────────────────────────────────────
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
        진입 모드에 따라 포지션 사이즈를 조정한다.

        Grid 모드: 기본 스테이크의 80% (리스크 분산, 여러 그리드 진입 대비)
        Trend 모드: 기본 스테이크 100% (확신 있는 추세에 풀 사이즈)
        """
        if entry_tag and "grid_buy" in entry_tag:
            # 그리드 모드는 여러 진입을 위해 사이즈를 줄임
            adjusted = proposed_stake * 0.8
            if min_stake is not None:
                return max(adjusted, min_stake)
            return adjusted

        return proposed_stake
