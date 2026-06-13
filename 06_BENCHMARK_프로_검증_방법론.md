# 프로 트레이더 벤치마킹 & 전략 검증 방법론

> 작성일: 2026-03-22
> 목적: 아마추어가 아닌 프로처럼 전략을 검증하고 테스트하는 방법

---

## 1. 현실 직시: 우리 전략 vs 프로 기준

### 현재 CombinedTA 백테스트 결과 (1h, 90일)

| 지표 | 우리 결과 | 프로 최소 기준 | 판정 |
|------|----------|--------------|------|
| Sharpe Ratio | N/A (손실) | > 1.0 (라이브) | ❌ |
| Max Drawdown | 3.88% | < 20% | ✅ |
| Win Rate | 23.7% | 전략별 다름 | ⚠️ 낮음 |
| Profit Factor | 0.23 | > 1.5 | ❌ |
| 총 수익 | -3.73% | > 0% | ❌ |
| 시장 대비 | +22.7% 선방 | 시장 대비 양수 | ✅ |
| 거래 수 | 38건 | > 400건 (95% 신뢰도) | ❌ 부족 |

**결론: 방어는 잘 하지만, 수익을 내지 못함. 전략 개선 필요.**

---

## 2. 프로 퀀트 펀드의 6단계 검증 파이프라인

```
1. 가설 수립 ("왜 이 edge가 존재하는가?")
   ↓
2. In-Sample 백테스트 (데이터 70%)
   → Sharpe > 1.5? Profit Factor > 1.5? Max DD < 20%?
   → NO → 전략 수정 또는 폐기
   ↓ YES
3. Out-of-Sample 테스트 (데이터 30%)
   → OOS 성과가 IS의 70% 이상?
   → NO → 오버피팅
   ↓ YES
4. Walk-Forward Analysis (롤링 윈도우)
   → 일관된 성과?
   ↓ YES
5. 몬테카를로 시뮬레이션 (500회+)
   → P95 드로다운 허용 범위 내?
   ↓ YES
6. Paper Trading (최소 3개월)
   → 라이브와 유사한 결과?
   ↓ YES
7. 소액 라이브 → 점진적 증액
```

### 핵심 법칙 (Marcos Lopez de Prado, Cornell 교수)
- 백테스팅은 **연구 도구가 아니다**. 가설 검증 도구다.
- **모든 백테스트는** 그 생산에 관여한 모든 시도(trials)와 함께 보고해야 한다.
- Sharpe 1.5에 부드러운 에퀴티 커브가 > 울퉁불퉁한 Sharpe 3.0

---

## 3. 현실적 벤치마크 기준

### Sharpe Ratio

| 수준 | 평가 |
|------|------|
| < 0.5 | 나쁨 - 전략 폐기 |
| 0.5 ~ 1.0 | 보통 - 리테일 최소 |
| **1.0 ~ 1.5** | **양호 - 라이브 목표치** |
| 1.5 ~ 2.0 | 우수 - 기관 기준 |
| > 3.0 | 의심 - 오버피팅 가능 |

> 백테스트 Sharpe 2.0 → 라이브에서 1.0~1.5로 하락하는 것이 일반적

### Max Drawdown

| 전략 유형 | 허용 범위 |
|-----------|---------|
| HFT/고빈도 | < 5% |
| 중빈도 (1h) | 10~20% |
| 스윙 | 15~25% |

> **라이브 드로다운 = 백테스트 x 1.5~2.0배**

### 통계적 유의성

| 신뢰도 | 필요 거래 수 |
|--------|------------|
| 70% | 107회 |
| **95%** | **385회** |
| 99% | 666회 |
| 실무 권장 | **400~600회** |

### Profit Factor

| 수준 | 평가 |
|------|------|
| < 1.0 | 손실 - 폐기 |
| 1.0 ~ 1.5 | 위험 - 수수료 후 손실 가능 |
| **> 1.5** | **최소 트레이딩 가능** |
| > 1.75 | 강한 성과 |
| > 5.0 | 오버피팅 의심 |

### 현실적 연간 수익률

| 수준 | 평가 |
|------|------|
| < 5% | 봇 운영비 대비 비효율 |
| **12~25%** | **현실적 목표** |
| 25~50% | 가능하나 리스크 높음 |
| > 50% | 의심 필요 |

---

## 4. 탑 Freqtrade 전략 벤치마크

### NostalgiaForInfinity (NFIX) - 가장 유명
- GitHub: iterativv/NostalgiaForInfinity (수천 Stars)
- 높은 승률, 합리적 드로다운
- 최적: 6~12 오픈 트레이드, 40~80 페어
- 단점: "위너를 달리게 놔두는" 능력 부족

### CombinedBinHAndCluc
- 볼린저 밴드 기반: BB 하단 매수, 중간밴드 매도
- max_open_trades = 2가 최적
- ROI: 0.05, Stop Loss: -0.05

### 성과 추적 플랫폼
- **strat.ninja** - 매월 모든 공개 전략 테스트
- **FreqST** (freqst.com) - 탑 전략 큐레이션

---

## 5. 아마추어 vs 프로 차이

| 아마추어 | 프로 |
|---------|------|
| "최고 수익" 백테스트에 집착 | 안정적 범위 내 파라미터 선택 |
| 하나의 백테스트로 판단 | IS + OOS + Walk-Forward + 몬테카를로 |
| 파라미터 10개+ 최적화 | 파라미터 3~5개 최소화 |
| Stop Loss 없이 운영 | 포지션 사이징 + Stop Loss 필수 |
| 즉시 라이브 투입 | 최소 3개월 Paper Trading |
| "좋은" 기간만 백테스트 | 불장/하락장/횡보장 모두 포함 |
| 슬리피지/수수료 무시 | 현실적 거래 비용 반영 |

### 핵심 경고
- 백테스트 수익률 100%+ → 높은 확률로 **lookahead bias**
- 라이브 수익률은 백테스트 대비 **20~40% 하락**
- Quantopian 888개 전략 연구: 백테스트 Sharpe와 라이브 성과 간 **상관관계 = 0**
- 리테일 알고 전략의 **58%가 라이브 3개월 내 붕괴** (2025 스탠포드)

---

## 6. 우리의 테스트 계획

### Phase 1: 전략 개선 (즉시)
1. NostalgiaForInfinity 전략 분석 및 핵심 로직 벤치마킹
2. CombinedTA exit 로직 개선 (현재 exit_signal 승률 9.7%)
3. Walk-Forward Analysis 구현

### Phase 2: 검증 (1-2주)
1. In-Sample (2025-07 ~ 2025-12) 백테스트
2. Out-of-Sample (2026-01 ~ 2026-03) 검증
3. 목표: Sharpe > 1.5, Profit Factor > 1.5, Max DD < 15%

### Phase 3: Paper Trading (3개월)
1. Binance Testnet에서 실시간 검증
2. 매주 성과 리뷰
3. 백테스트 대비 성과 괴리 모니터링

### Phase 4: 소액 라이브
1. 최소 400거래 달성 후 통계 검증
2. $50-100 소액으로 시작
3. 점진적 증액

---

## Sources
- NostalgiaForInfinity: https://github.com/iterativv/NostalgiaForInfinity
- Strat.ninja: https://strat.ninja/
- QuantStart Sharpe: https://www.quantstart.com/articles/Sharpe-Ratio-for-Algorithmic-Trading-Performance-Measurement/
- Marcos Lopez de Prado DSR: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551
- Interactive Brokers Walk-Forward: https://www.interactivebrokers.com/campus/ibkr-quant-news/the-future-of-backtesting-a-deep-dive-into-walk-forward-analysis/
- Build Alpha Curve Fitting: https://www.buildalpha.com/3-simple-ways-to-reduce-the-risk-of-curve-fitting/
