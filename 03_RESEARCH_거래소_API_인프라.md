# 거래소 API & 인프라 리서치

> 조사일: 2026-03-22

## 1. Binance API (글로벌 1위)

### 기본 URL
| 타입 | URL |
|------|-----|
| REST | `https://api.binance.com` (대안: api1-api4) |
| WebSocket Stream | `wss://stream.binance.com:9443` |
| WebSocket API | `wss://ws-api.binance.com:443/ws-api/v3` |
| Market Data | `https://data-api.binance.vision` |
| **테스트넷 REST** | `https://testnet.binance.vision/api` |
| **테스트넷 WS** | `wss://ws-api.testnet.binance.vision/ws-api/v3` |

### Rate Limits
- IP 기반 추적
- `X-MBX-USED-WEIGHT-*` 헤더로 사용량 모니터링
- 초과시: 429 → 반복시 418 (IP 밴: 2분~3일)
- `Retry-After` 헤더 제공

### 인증
HMAC-SHA256, RSA (2048-4096 bit), Ed25519

### 테스트넷
- 가상 자금 자동 지급
- 프로덕션과 동일한 Rate Limit
- 월간 리셋
- `/sapi` 엔드포인트 미지원

### WebSocket Stream
- 1,024 스트림/연결
- 5 수신 메시지/초
- 300 연결/5분/IP
- 24시간 연결 수명
- 20초마다 ping → 60초 내 pong 필수

### 주문 타입
Limit, Market, Stop-Loss, Stop-Limit, Take-Profit, Trailing Stop, IOC, FOK, Post-Only, Iceberg

---

## 2. Upbit API (한국 1위)

### Rate Limits
| 엔드포인트 | 제한 |
|-----------|------|
| Quotation API | 10회/초/IP |
| Exchange API | 30회/초/계정 |
| **주문** | **8회/초/계정** |
| WebSocket 연결 | 5회/초 |
| Origin 헤더 포함 | **10초당 1회** (주의!) |

### 주문 타입
- `limit` - 지정가
- `market` - 시장가 매도
- `price` - 시장가 매수 (KRW 금액 지정)
- `best` - 최유리 호가
- IOC, FOK, Post-Only
- **스톱로스 미지원** (자체 구현 필요)

### WebSocket 채널
Ticker, Trade, Orderbook, Candle, MyOrder, MyAsset

### 테스트
주문 파라미터 검증 엔드포인트만 존재 (풀 샌드박스 없음)

### 한국 규제
- 실명확인 입출금 (K-Bank 연동)
- Travel Rule (100만원 이상 외부 이체시 인증)
- KYC 필수
- API 자동매매는 합법

---

## 3. Bybit API (V5 통합)

### URL
| 타입 | URL |
|------|-----|
| REST | `https://api.bybit.com` |
| WebSocket | `wss://stream.bybit.com` |
| **데모 REST** | `https://api-demo.bybit.com` |
| **데모 WS** | `wss://stream-demo.bybit.com` |

### Rate Limits
| 작업 | 제한 |
|------|------|
| IP HTTP | 600회/5초 |
| 주문 생성/취소 | 10-20/초 |
| 조회 | 50/초 |
| WS 연결 | 500/5분 |

### 데모 트레이딩
- 7일간 주문 보관
- 최대 100,000 USDT 가상자금

---

## 4. OKX API (V5)

### 인증
API Key + Secret Key + **Passphrase** (3개 필요)

### 데모 트레이딩
헤더에 `x-simulated-trading: 1` 추가만 하면 됨

### Rate Limits
| 엔드포인트 | 제한 |
|-----------|------|
| 서브계정 주문 | 1,000회/2초 |
| WS 연결 | 3회/초 |
| WS 구독 | 480/시간/연결 |
| VIP5+ | 최대 10,000회/2초 |

### 주문 타입
Limit, Market, Post-Only, FOK, IOC, **TWAP**, **Iceberg**, Trailing Stop

---

## 5. CCXT 라이브러리 (필수)

```bash
pip install ccxt   # v4.5.44 (2026-03-17)
```

### 통합 API 예시

```python
import ccxt

exchange = ccxt.binance({
    'apiKey': 'KEY',
    'secret': 'SECRET',
})

# 시세
ticker = exchange.fetch_ticker('BTC/USDT')
orderbook = exchange.fetch_order_book('BTC/USDT')
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h')

# 잔고
balance = exchange.fetch_balance()

# 주문
order = exchange.create_limit_buy_order('BTC/USDT', 0.001, 50000)
exchange.cancel_order(order['id'], 'BTC/USDT')
```

### CCXT Pro (WebSocket)

```python
import ccxt.pro as ccxtpro

exchange = ccxtpro.binance()

# 실시간 스트리밍
orderbook = await exchange.watch_order_book('BTC/USDT')
trades = await exchange.watch_trades('BTC/USDT')
ticker = await exchange.watch_ticker('BTC/USDT')

# 개인 스트림
orders = await exchange.watch_orders()
balance = await exchange.watch_balance()

# WS 주문 (지원 거래소)
order = await exchange.create_order_ws('BTC/USDT', 'limit', 'buy', 0.001, 50000)
```

---

## 6. 주문 타입 거래소 비교

| 주문 타입 | Binance | Upbit | Bybit | OKX |
|----------|---------|-------|-------|-----|
| Limit | O | O | O | O |
| Market | O | O | O | O |
| Stop-Loss | O | **X** | O | O |
| Trailing Stop | O | **X** | O | O |
| IOC | O | O | O | O |
| FOK | O | O | O | O |
| TWAP | X | X | X | O |
| Iceberg | O | X | X | O |
| WS 주문 | O | **X** | O | O |

---

## 7. 테스트넷/샌드박스 비교

| 거래소 | 샌드박스 | 방식 | 제한 |
|--------|---------|------|------|
| **Binance** | 완전한 테스트넷 | URL 변경 | 월간 리셋, /sapi 미지원 |
| **Bybit** | 데모 계정 | URL 변경 | 7일 주문 보관 |
| **OKX** | 데모 | 헤더 플래그 | 입출금 불가 |
| **Upbit** | 파라미터 검증만 | 테스트 엔드포인트 | 가상잔고 없음 |

---

## 8. WebSocket vs REST

| 항목 | REST | WebSocket |
|------|------|-----------|
| 연결 | 요청-응답 | 영구 양방향 |
| 지연 | 높음 (매번 TCP 핸드셰이크) | 낮음 (한번 연결) |
| 데이터 | 폴링 (요청 사이 빈 구간) | 푸시 (실시간) |
| Rate Limit | 매 요청 소모 | 연결 1회, 데이터 무제한 |
| 주문 실행 | 표준 (모든 거래소) | 일부 거래소 (더 빠름) |

**모범 아키텍처**: WebSocket(시세 수신) + REST(주문 실행)

---

## 9. Rate Limiting 전략

| 전략 | 설명 |
|------|------|
| Token Bucket | 가용 요청 카운터 관리 |
| Response Header | `X-MBX-USED-WEIGHT-*`, `Remaining-Req` 모니터링 |
| Exponential Backoff | 429시 `Retry-After` 활용 |
| Request Queue | 모든 API 호출 큐잉, 제한 이하 속도로 처리 |
| Weight Awareness | 엔드포인트별 가중치 차등 추적 (Binance) |
