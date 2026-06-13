# Freqtrade 암호화폐 자동매매 봇

Binance 거래소를 기반으로 한 암호화폐 자동매매 봇입니다. [Freqtrade](https://www.freqtrade.io/) 프레임워크를 사용하며, 기술적 분석 지표를 활용한 다양한 전략을 구현합니다.

---

## 프로젝트 구조

```
freqtrade_bot/
├── README.md
├── .gitignore
├── scripts/
│   ├── run.sh              # 통합 실행 스크립트
│   └── download_data.sh    # 히스토리컬 데이터 다운로드
└── user_data/
    ├── config.json          # 봇 설정 (Testnet/Dry-run 기본)
    ├── config_production.json  # 실전 설정 (git 추적 안함)
    ├── data/                # 캔들 데이터 (자동 생성)
    ├── strategies/          # 전략 파일
    │   ├── CombinedTA.py    # Phase 1: 복합 기술적 분석 전략
    │   └── AdaptiveGrid.py  # Phase 2: 적응형 그리드 전략
    ├── hyperopts/           # 하이퍼파라미터 최적화 결과
    ├── plot/                # 백테스트 차트
    └── logs/                # 봇 실행 로그
```

---

## 설치 방법

### 1단계: Python 환경 준비

Python 3.10 이상이 필요합니다.

```bash
# Python 버전 확인
python3 --version
```

### 2단계: Freqtrade 설치

```bash
# 방법 1: pip 설치 (권장)
pip install freqtrade

# 방법 2: 소스에서 설치
git clone https://github.com/freqtrade/freqtrade.git
cd freqtrade
./setup.sh -i
```

### 3단계: 프로젝트 설정

```bash
# 프로젝트 디렉토리로 이동
cd freqtrade_bot

# 스크립트 실행 권한 부여
chmod +x scripts/run.sh
chmod +x scripts/download_data.sh

# 히스토리컬 데이터 다운로드
./scripts/download_data.sh
```

### 4단계: API 키 설정

`user_data/config.json`에서 Binance API 키를 설정합니다 (아래 "설정 가이드" 참조).

---

## 전략 설명

### Phase 1: CombinedTA (복합 기술적 분석)

여러 기술적 지표를 조합하여 매수/매도 신호를 생성하는 전략입니다.

**사용 지표:**
| 지표 | 역할 | 설정 |
|------|------|------|
| EMA (지수이동평균) | 추세 판단 | EMA 9 / EMA 21 크로스 |
| RSI (상대강도지수) | 과매수/과매도 판별 | 매수 < 30, 매도 > 70 |
| Volume (거래량) | 신호 확인 | 평균 대비 1.5배 이상 |
| MACD | 모멘텀 확인 | MACD 라인 & 시그널 크로스 |
| ADX (평균방향지수) | 추세 강도 확인 | ADX > 25 (강한 추세) |

**매수 조건 (모두 충족 시):**
- EMA 9가 EMA 21 위로 교차 (골든크로스)
- RSI가 30 이하에서 반등
- 거래량이 20일 평균의 1.5배 이상
- MACD 히스토그램이 양수 전환
- ADX > 25 (추세 존재 확인)

**매도 조건 (하나라도 충족 시):**
- EMA 9가 EMA 21 아래로 교차 (데드크로스)
- RSI가 70 초과
- MACD 히스토그램이 음수 전환

---

### Phase 2: AdaptiveGrid (적응형 그리드 전략)

시장 상황에 따라 Grid Trading과 Trend Following을 자동으로 전환하는 전략입니다.

**작동 방식:**
1. **시장 상태 판별**: ADX와 볼린저 밴드 폭으로 현재 시장이 횡보(레인지)인지 추세장인지 판별
2. **레인지 시장 (ADX < 20)**: 그리드 매매 활성화 - 일정 가격 간격으로 매수/매도 주문 배치
3. **추세 시장 (ADX >= 20)**: 트렌드 팔로잉 활성화 - 추세 방향으로 포지션 진입

**장점:**
- 횡보장에서도 수익 창출 가능
- 추세장에서 큰 움직임 포착 가능
- 시장 상황에 자동 적응

---

### Phase 3: FreqAI (향후 구현 예정)

머신러닝 기반 예측 모델을 활용한 전략입니다.

**계획:**
- FreqAI 프레임워크 활용
- LightGBM / XGBoost 모델 학습
- 피처 엔지니어링 (기술적 지표 + 온체인 데이터)
- 실시간 모델 재학습

---

## 사용법

### 데이터 다운로드

백테스트에 필요한 과거 캔들 데이터를 다운로드합니다.

```bash
# 기본 다운로드 (90일, 5m/15m/1h)
./scripts/download_data.sh

# 기간 지정 (예: 180일)
./scripts/download_data.sh 180

# run.sh를 통한 간단 다운로드 (60일, 5m만)
./scripts/run.sh download-data
```

### 백테스트 실행

과거 데이터로 전략 성능을 검증합니다.

```bash
# CombinedTA 전략 백테스트
./scripts/run.sh backtest

# AdaptiveGrid 전략 백테스트
./scripts/run.sh backtest-grid

# 전체 전략 비교 백테스트
./scripts/run.sh backtest-all

# 수익 차트 생성
./scripts/run.sh plot
```

### Paper Trading (Dry-run)

실제 자금 없이 모의 거래를 실행합니다. 전략 검증에 필수적인 단계입니다.

```bash
# CombinedTA로 모의 거래
./scripts/run.sh dry-run

# AdaptiveGrid로 모의 거래
./scripts/run.sh dry-run-grid
```

모의 거래 중 웹 대시보드에서 실시간 모니터링이 가능합니다:
- URL: http://127.0.0.1:8080
- 기본 계정: freqtrader / freqtrader

### 하이퍼파라미터 최적화

전략의 파라미터를 자동으로 최적화합니다.

```bash
./scripts/run.sh hyperopt
```

### 실전 투입

> **주의: 실제 자금이 사용됩니다. 반드시 충분한 백테스트와 Paper Trading을 거친 후 진행하세요.**

```bash
# 실전 매매 시작 (2단계 확인 절차 포함)
./scripts/run.sh trade
```

실전 투입 전 체크리스트:
- [ ] 백테스트 결과가 만족스러운가?
- [ ] 최소 2주 이상 Paper Trading을 했는가?
- [ ] Paper Trading 결과가 백테스트와 유사한가?
- [ ] 손실 가능 금액을 설정했는가?
- [ ] Telegram 알림을 설정했는가?
- [ ] Binance API 키에 출금 권한을 비활성화했는가?

---

## 설정 가이드

### Binance API 키 발급 방법

1. [Binance](https://www.binance.com) 로그인
2. **계정** > **API 관리** 이동
3. **API 생성** 클릭 (라벨: `freqtrade_bot`)
4. 2FA 인증 완료
5. **API Key**와 **Secret Key** 복사
6. API 권한 설정:
   - **읽기**: 활성화
   - **현물 거래**: 활성화
   - **출금**: 반드시 **비활성화** (보안!)
   - **IP 제한**: 가능하면 봇 실행 서버 IP만 허용

### config.json 설정

`user_data/config.json`에서 API 키를 입력합니다:

```json
{
    "exchange": {
        "name": "binance",
        "key": "여기에_API_KEY_입력",
        "secret": "여기에_SECRET_KEY_입력"
    }
}
```

**실전용 설정 파일** 만들기 (권장):

```bash
# 테스트 설정을 복사하여 실전 설정 생성
cp user_data/config.json user_data/config_production.json
```

`config_production.json`에서 변경할 항목:
- `dry_run`: `false`로 변경
- `dry_run_wallet`: 제거
- API `urls`에서 testnet URL 제거 (실제 Binance URL 사용)
- API key/secret 입력

> `config_production.json`은 `.gitignore`에 포함되어 있어 git에 추적되지 않습니다.

### Telegram 알림 설정

1. Telegram에서 [@BotFather](https://t.me/BotFather)에게 `/newbot` 명령 전송
2. 봇 이름과 username 설정
3. 발급된 **Bot Token** 복사
4. [@userinfobot](https://t.me/userinfobot)에게 메시지 전송하여 **Chat ID** 확인
5. `config.json`에 설정:

```json
{
    "telegram": {
        "enabled": true,
        "token": "여기에_BOT_TOKEN_입력",
        "chat_id": "여기에_CHAT_ID_입력"
    }
}
```

설정 후 봇이 실행되면 매수/매도, 수익률, 오류 등의 알림을 Telegram으로 받을 수 있습니다.

---

## 리스크 경고

> **암호화폐 자동매매는 높은 위험을 수반합니다.**

- 과거 백테스트 성과가 미래 수익을 보장하지 않습니다.
- 자동매매 봇은 예상치 못한 시장 상황에서 큰 손실을 발생시킬 수 있습니다.
- **절대로 잃어도 되는 금액 이상을 투자하지 마세요.**
- API 키에 출금 권한을 부여하지 마세요.
- 봇 실행 중에도 정기적으로 포지션을 확인하세요.
- 거래소 장애, 네트워크 문제 등 외부 요인으로 인한 손실이 발생할 수 있습니다.
- 이 프로젝트는 교육 및 연구 목적이며, 투자 조언이 아닙니다.

---

## 로드맵

| 단계 | 내용 | 상태 |
|------|------|------|
| Phase 1 | CombinedTA 전략 (EMA + RSI + Volume + MACD + ADX) | 구현 중 |
| Phase 1.5 | 백테스트 및 파라미터 최적화 | 예정 |
| Phase 2 | AdaptiveGrid 전략 (Grid + Trend 자동 전환) | 예정 |
| Phase 2.5 | Paper Trading 검증 (최소 2주) | 예정 |
| Phase 3 | FreqAI 머신러닝 전략 | 예정 |
| Phase 4 | 실전 투입 (소액 테스트) | 예정 |
| Phase 5 | 모니터링 대시보드 구축 | 예정 |
| Phase 6 | 다중 거래소 지원 | 예정 |

---

## 참고 자료

- [Freqtrade 공식 문서](https://www.freqtrade.io/en/stable/)
- [Freqtrade GitHub](https://github.com/freqtrade/freqtrade)
- [Binance API 문서](https://binance-docs.github.io/apidocs/)
- [TA-Lib 지표 목록](https://ta-lib.github.io/ta-lib-python/)
