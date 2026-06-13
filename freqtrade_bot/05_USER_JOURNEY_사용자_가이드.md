# User Journey - 사용자 가이드

> 처음부터 끝까지, 어디서 뭘 하면 되는지 한눈에 보는 가이드

---

## 전체 흐름 (Big Picture)

```
설치 → API 키 발급 → 데이터 다운로드 → 백테스트 → Paper Trading → 소액 실전
 ①        ②              ③              ④           ⑤            ⑥
```

---

## ① 설치 (1회만)

### 어디서?
터미널(Terminal.app 또는 iTerm2)

### 뭘 하나?
```bash
# 프로젝트 폴더로 이동
cd ~/Library/CloudStorage/GoogleDrive-davidlikessangria@gmail.com/My\ Drive/Python/002_Share_Contents_notion/002-7_Crypto_Auto_Trading/freqtrade_bot

# 설치 실행 (Python 3.11+ 자동 감지)
./setup.sh
```

### 뭐가 설치되나?
- Python 가상환경 (.venv)
- Freqtrade (트레이딩 봇 엔진)
- TA-Lib (기술 지표 라이브러리)
- LightGBM (AI용, Phase 3)
- 기타 의존성

### 설치 후 확인
```bash
source .venv/bin/activate
freqtrade --version
# → freqtrade 2024.x 출력되면 성공
```

---

## ② Binance API 키 발급

### 어디서?
웹 브라우저 → https://testnet.binance.vision (테스트넷, 무료!)

### 뭘 하나?
1. GitHub 계정으로 로그인
2. "Generate HMAC_SHA256 Key" 클릭
3. **API Key**와 **Secret Key** 복사

### 어디에 넣나?
`user_data/config.json` 파일을 편집기(VS Code)로 열고:

```json
"exchange": {
    "name": "binance",
    "key": "여기에_API_KEY_붙여넣기",
    "secret": "여기에_SECRET_KEY_붙여넣기",
```

> ⚠️ **테스트넷이라 가상 돈입니다. 실제 돈 아님!** 안심하고 테스트하세요.

---

## ③ 데이터 다운로드

### 어디서?
터미널 (가상환경 활성화된 상태)

### 뭘 하나?
```bash
# 가상환경 활성화 (매번 터미널 열 때)
source .venv/bin/activate

# 90일치 과거 데이터 다운로드 (5분/15분/1시간 봉)
./scripts/download_data.sh
```

### 얼마나 걸리나?
- 5개 페어 × 3개 타임프레임 = 약 2-5분

### 뭐가 생기나?
`user_data/data/binance/` 폴더에 JSON 파일들이 생김
- `BTC_USDT-5m.json` (5분봉 데이터)
- `ETH_USDT-1h.json` (1시간봉 데이터) 등

---

## ④ 백테스트 (과거 데이터로 전략 검증)

### 어디서?
터미널

### 뭘 하나?
```bash
# Phase 1 전략 (EMA + RSI + Volume) 백테스트
./scripts/run.sh backtest

# Phase 2 전략 (Grid + Trend 자동전환) 백테스트
./scripts/run.sh backtest-grid

# 둘 다 한번에
./scripts/run.sh backtest-all
```

### 결과를 어떻게 보나?

터미널에 바로 출력됩니다:

```
========== BACKTESTING REPORT ==========
│   Pair     │   Trades │   Avg Profit % │   Tot Profit USDT │   Win  Draw  Loss │
│ BTC/USDT   │       23 │           1.2% │             28.5  │   15    2     6   │
│ ETH/USDT   │       31 │           0.9% │             22.1  │   19    1    11   │
...
│   TOTAL    │      102 │           1.0% │            103.2  │   65    8    29   │

=============== SUMMARY METRICS ===============
│ Total trades          │ 102                   │
│ Win rate              │ 63.7%                 │
│ Max drawdown          │ 8.2%                  │
│ Sharpe ratio          │ 1.45                  │
│ Profit factor         │ 1.82                  │
```

### 핵심 지표 보는 법

| 지표 | 좋은 값 | 의미 |
|------|---------|------|
| **Win Rate** | > 55% | 전체 거래 중 수익 비율 |
| **Profit Factor** | > 1.5 | 총 이익 / 총 손실 |
| **Max Drawdown** | < 15% | 최대 손실 폭 (낮을수록 좋음) |
| **Sharpe Ratio** | > 1.0 | 위험 대비 수익률 |
| **Total Profit** | > 0 | 최종 수익 (USDT) |

### 차트로 보고 싶다면?
```bash
./scripts/run.sh plot
# → user_data/plot/ 폴더에 HTML 파일 생성 → 브라우저로 열기
```

---

## ⑤ Paper Trading (가상 돈으로 실시간 테스트)

### 어디서?
터미널 + 웹 브라우저 (FreqUI)

### 뭘 하나?

**터미널에서 봇 시작:**
```bash
# Phase 1 전략으로 Paper Trading 시작
./scripts/run.sh dry-run

# 또는 Phase 2 전략
./scripts/run.sh dry-run-grid
```

**봇이 시작되면:**
```
2026-03-22 10:00:00 - freqtrade - INFO - Starting freqtrade in Dry-run mode
2026-03-22 10:00:01 - freqtrade - INFO - Searching 5 pairs...
2026-03-22 10:05:00 - freqtrade - INFO - BUY - BTC/USDT @ 87,500 (RSI: 32, EMA cross)
```

### 모니터링 방법 1: FreqUI (웹 대시보드)

웹 브라우저를 열고:
```
http://127.0.0.1:8080
```

로그인:
- Username: `freqtrader`
- Password: `freqtrader`

**FreqUI에서 볼 수 있는 것들:**
- 📊 실시간 수익 차트
- 📋 현재 오픈 포지션 목록
- 📈 페어별 수익/손실
- ⚙️ 봇 설정 변경
- 🔄 전략 변경 (재시작 없이)
- 📉 일간/주간/월간 퍼포먼스

### 모니터링 방법 2: Telegram 알림 (선택)

Telegram 설정하면 매매할 때마다 알림이 옴:
```
🟢 매수: BTC/USDT @ $87,500
   전략: CombinedTA | RSI: 32 | Volume: 1.8x

🔴 매도: BTC/USDT @ $89,200 (+1.94%)
   수익: $19.4 | 보유시간: 2h 15m
```

설정법:
1. Telegram에서 @BotFather 찾기
2. `/newbot` 명령으로 봇 생성
3. Token 받기
4. @userinfobot 으로 chat_id 확인
5. config.json에 입력:
```json
"telegram": {
    "enabled": true,
    "token": "123456:ABC-DEF...",
    "chat_id": "987654321"
}
```

### 모니터링 방법 3: 터미널 로그

봇 실행 중인 터미널에 실시간 로그가 출력됨:
```
10:05:00 - BUY  BTC/USDT @ 87500 (signal: ema_cross + rsi_oversold)
12:20:00 - SELL BTC/USDT @ 89200 (+1.94%) [trailing_stop]
12:20:01 - Profit: 19.4 USDT | Total: 1019.4 USDT (+1.94%)
```

### 봇 중지
터미널에서 `Ctrl + C` 누르면 안전하게 종료됨

### Paper Trading 얼마나 해야 하나?
- **최소 1-2주** 권장
- 다양한 시장 상황 (상승/하락/횡보) 경험해야 전략의 실제 성능 파악 가능
- 백테스트 결과와 크게 다르면 전략 재검토 필요

---

## ⑥ 소액 실전 투입 (선택, 준비 되었을 때만)

### 사전 체크리스트

- [ ] Paper Trading 2주 이상 완료
- [ ] Win Rate 55% 이상 확인
- [ ] Max Drawdown 15% 이하
- [ ] Binance 실계정 API 키 발급 (출금 권한 OFF!)
- [ ] 잃어도 되는 금액만 ($50-100로 시작)

### 뭘 하나?

1. Binance 실계정에서 API 키 발급 (https://www.binance.com/en/my/settings/api-management)
   - ✅ Enable Spot Trading
   - ❌ Enable Withdrawals (절대 켜지 마세요!)
   - ✅ Restrict to trusted IPs (가능하면)

2. `config_production.json`에 실계정 API 키 입력

3. 실전 시작:
```bash
./scripts/run.sh trade
# 두 번 확인 프롬프트가 나옴 - 신중하게!
```

---

## 일상 운영 루틴

### 매일
- FreqUI (http://127.0.0.1:8080) 에서 수익/손실 확인
- Telegram 알림으로 매매 내역 확인
- 비정상적인 손실이 없는지 체크

### 매주
- 백테스트 재실행 (최근 데이터로)
- Hyperopt로 파라미터 재최적화:
  ```bash
  ./scripts/run.sh hyperopt
  ```
- Win Rate, Drawdown 추이 확인

### 비상 시
```bash
# 즉시 봇 중지
Ctrl + C (터미널에서)

# 또는 FreqUI에서 "Stop" 버튼 클릭
```

---

## 자주 쓰는 명령어 요약

| 명령어 | 설명 |
|--------|------|
| `source .venv/bin/activate` | 가상환경 활성화 (매번) |
| `./scripts/download_data.sh` | 과거 데이터 다운로드 |
| `./scripts/run.sh backtest` | Phase 1 백테스트 |
| `./scripts/run.sh backtest-grid` | Phase 2 백테스트 |
| `./scripts/run.sh dry-run` | Paper Trading 시작 |
| `./scripts/run.sh trade` | 실전 투입 (주의!) |
| `./scripts/run.sh hyperopt` | 파라미터 최적화 |
| `./scripts/run.sh plot` | 수익 차트 생성 |
| `Ctrl + C` | 봇 안전 종료 |

---

## 폴더 구조 설명

```
freqtrade_bot/
├── .venv/                    ← Python 가상환경 (자동 생성)
├── setup.sh                  ← 설치 스크립트 (1회만 실행)
├── scripts/
│   ├── run.sh                ← 모든 명령어의 진입점
│   └── download_data.sh      ← 데이터 다운로드
└── user_data/
    ├── config.json           ← 설정 (테스트넷, 편집 필요: API 키)
    ├── config_production.json ← 실전 설정 (위험!)
    ├── strategies/
    │   ├── CombinedTA.py     ← Phase 1 전략
    │   └── AdaptiveGrid.py   ← Phase 2 전략
    ├── data/                  ← 과거 데이터 (자동 생성)
    ├── logs/                  ← 로그 파일
    └── backtest_results/      ← 백테스트 결과
```

---

## 문제 발생시

| 문제 | 해결 |
|------|------|
| `freqtrade: command not found` | `source .venv/bin/activate` 실행 |
| `No data found` | `./scripts/download_data.sh` 재실행 |
| API 키 오류 | config.json의 key/secret 확인 |
| 봇이 거래를 안함 | 조건이 까다로움 - 정상. 로그에서 "No entry signal" 확인 |
| FreqUI 접속 불가 | 봇이 실행 중인지 확인. http://127.0.0.1:8080 |
