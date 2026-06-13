# 오픈소스 크립토 트레이딩 봇 리서치

> 조사일: 2026-03-22

## 1. Freqtrade - 압도적 1위 (47,900 Stars)

- **GitHub**: https://github.com/freqtrade/freqtrade
- **언어**: Python 3.11+ | **라이선스**: GPL-3.0
- **마지막 업데이트**: 2026-03-22 (매일 커밋)
- **스택**: Python, SQLite, CCXT, TA-Lib, pandas, numpy, scikit-learn, LightGBM, PyTorch

### 핵심 기능
- **FreqAI**: ML 기반 적응형 예측 (LightGBM, XGBoost, CatBoost, PyTorch, 강화학습)
- **Hyperopt**: 전략 파라미터 자동 최적화
- **백테스팅**: 수수료/슬리피지 반영한 현실적 백테스트
- **Dry-run 모드**: Paper Trading
- **Telegram/WebUI(FreqUI)**: 원격 제어
- **Edge Positioning**: 리스크 관리
- **Trailing Stop-loss**: 다양한 스톱로스 전략
- **선물 거래**: 레버리지/숏 지원

### 지원 거래소
Binance, Bybit, OKX, Kraken, Gate.io, Bitget, Bitmart, HTX, Hyperliquid, BingX 등

### 강점
- 커뮤니티 최대, 문서 최고
- FreqAI = 실시간 자동 재학습 ML (프로덕션급)
- JOSS 학술지 게재 (peer-reviewed)
- 커뮤니티 공유 전략 수천개

### 약점
- ML 기능 학습곡선 높음
- 전략 개발은 Python 필수
- 싱글스레드 백테스트 (벡터화 아님)

---

## 2. Hummingbot (17,800 Stars)

- **GitHub**: https://github.com/hummingbot/hummingbot
- **언어**: Python | **라이선스**: Apache 2.0
- **마지막 업데이트**: 2026-03-22

### 핵심 기능
- 마켓 메이킹 (Avellaneda-Stoikov 모델)
- 크로스 거래소 차익거래
- DEX 통합 (Uniswap, dYdX, PancakeSwap 등)
- 140+ 거래소 지원
- $34B+ 거래량 달성

### 강점
- 마켓 메이킹/유동성 공급 최강
- DEX 통합 (AMM 거래 가능)
- Apache 2.0 (상용 친화적)

### 약점
- Docker 기반 복잡한 설정
- 방향성 매매보다는 MM 특화
- 백테스팅이 Freqtrade만큼 성숙하지 않음

---

## 3. Jesse (7,600 Stars)

- **GitHub**: https://github.com/jesse-ai/jesse
- **언어**: Python | **라이선스**: MIT
- **마지막 업데이트**: 2026-03-21

### 핵심 기능
- 가장 깔끔한 Python 전략 API
- 300+ 내장 지표
- Lookahead bias 방지 보장
- JesseGPT 전략 작성 보조
- 멀티 타임프레임/심볼 동시 지원

### 강점
- 가장 Pythonic한 전략 인터페이스
- 초보자 친화적, 아름다운 WebUI
- MIT 라이선스

### 약점
- 커뮤니티 Freqtrade보다 작음
- ML/AI 통합 부족
- 일부 고급 기능 유료 (Jesse Pro)

---

## 4. OctoBot (5,500 Stars)

- **GitHub**: https://github.com/Drakkar-Software/OctoBot
- **언어**: Python | **라이선스**: GPL-3.0
- **마지막 업데이트**: 2026-03-22

### 핵심 기능
- Grid Trading, DCA, Crypto Basket
- OpenAI/Ollama AI 커넥터 (ChatGPT, Llama)
- TradingView 웹훅 연동
- 모바일 앱 (iOS/Android)
- 노코드 기본 전략

### 강점
- 가장 사용자 친화적 (Web/Mobile/Telegram)
- AI 커넥터 고유 기능
- 코딩 없이 기본 전략 사용 가능

### 약점
- 고급 커스터마이징 제한적
- LLM 기반 트레이딩은 실험적

---

## 5. FinRL - AI 연구용 (14,250 Stars)

- **GitHub**: https://github.com/AI4Finance-Foundation/FinRL
- **언어**: Python | **라이선스**: MIT
- **특화**: 강화학습 (DQN, DDPG, PPO, A2C, SAC, TD3)

### 강점
- Columbia University 출신 학술급 프레임워크
- 가장 포괄적인 RL-for-Trading 프레임워크

### 약점
- 연구용 (프로덕션 봇 아님)
- ML 전문지식 필요

---

## 6. 기타 주목할 프로젝트

| 프로젝트 | Stars | 언어 | 특화 |
|----------|-------|------|------|
| Backtrader | 20,900 | Python | 백테스팅 프레임워크 |
| CCXT | 41,500 | Multi | 113+ 거래소 통합 API |
| VectorBT | 6,900 | Python | 초고속 벡터화 백테스팅 |
| TA-Lib | 11,800 | Python/C | 200+ 기술 지표 |
| OpenTrader | 2,300 | TypeScript | Grid/DCA, 모던 UI |
| BBGO | 1,600 | Go | Grid/MM, 빠른 실행 |
| HFTBacktest | 3,800 | Rust/Python | HFT 시뮬레이션 |
| QuantStats | 6,900 | Python | 포트폴리오 분석/리포팅 |

---

## 비교 요약

| 프로젝트 | Stars | 최적 용도 | ML/AI | 난이도 |
|----------|-------|----------|-------|--------|
| **Freqtrade** | 47,900 | 올라운드 최강 | FreqAI (최고) | 중 |
| **Hummingbot** | 17,800 | 마켓메이킹/HFT | 없음 | 상 |
| **Jesse** | 7,600 | 깔끔한 전략개발 | 기본 | 중하 |
| **OctoBot** | 5,500 | 노코더/AI연동 | LLM 연동 | 하 |
| **FinRL** | 14,250 | RL 연구 | 핵심 목적 | 최상 |
