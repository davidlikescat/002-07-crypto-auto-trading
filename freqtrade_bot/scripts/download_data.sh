#!/bin/bash
# ============================================================
# Freqtrade Bot - 히스토리컬 데이터 다운로드 스크립트
#
# Binance에서 백테스트용 과거 데이터를 다운로드합니다.
# - 페어: BTC/USDT, ETH/USDT, SOL/USDT, BNB/USDT, XRP/USDT
# - 타임프레임: 5m, 15m, 1h
# - 기간: 90일
# - 거래소: Binance
#
# Usage: ./scripts/download_data.sh [days]
#   days: 다운로드할 일수 (기본값: 90)
# ============================================================

set -e

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
USER_DATA="$PROJECT_DIR/user_data"
CONFIG="$USER_DATA/config.json"
DATA_DIR="$USER_DATA/data"

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# 로그 함수
info() { echo -e "${BLUE}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }

# 설정
DAYS=${1:-90}
EXCHANGE="binance"
PAIRS="BTC/USDT,ETH/USDT,SOL/USDT,BNB/USDT,XRP/USDT"
TIMEFRAMES=("5m" "15m" "1h")

# freqtrade 설치 확인
if ! command -v freqtrade &> /dev/null; then
    error "freqtrade가 설치되지 않았습니다."
    echo "  설치: pip install freqtrade"
    exit 1
fi

# config 파일 확인
if [ ! -f "$CONFIG" ]; then
    error "config.json을 찾을 수 없습니다: $CONFIG"
    exit 1
fi

# 데이터 디렉토리 생성
mkdir -p "$DATA_DIR"

echo ""
echo -e "${CYAN}============================================${NC}"
echo -e "${CYAN}  Freqtrade 히스토리컬 데이터 다운로드${NC}"
echo -e "${CYAN}============================================${NC}"
echo ""
echo "  거래소:     $EXCHANGE"
echo "  페어:       $PAIRS"
echo "  타임프레임: ${TIMEFRAMES[*]}"
echo "  기간:       최근 ${DAYS}일"
echo "  저장 경로:  $DATA_DIR"
echo ""
echo -e "${CYAN}============================================${NC}"
echo ""

TOTAL=${#TIMEFRAMES[@]}
CURRENT=0

for TF in "${TIMEFRAMES[@]}"; do
    CURRENT=$((CURRENT + 1))
    info "[$CURRENT/$TOTAL] 타임프레임 ${TF} 데이터 다운로드 중..."

    freqtrade download-data \
        --config "$CONFIG" \
        --pairs $PAIRS \
        --timeframe "$TF" \
        --days "$DAYS" \
        --datadir "$DATA_DIR" \
        --exchange "$EXCHANGE"

    success "타임프레임 ${TF} 완료!"
    echo ""
done

echo -e "${CYAN}============================================${NC}"
success "전체 데이터 다운로드 완료!"
echo ""

# 다운로드된 파일 목록 출력
info "다운로드된 데이터 파일:"
if [ -d "$DATA_DIR" ]; then
    find "$DATA_DIR" -name "*.json" -o -name "*.json.gz" 2>/dev/null | sort | while read -r file; do
        SIZE=$(du -h "$file" | cut -f1)
        echo "  $SIZE  $(basename "$file")"
    done
fi
echo ""
