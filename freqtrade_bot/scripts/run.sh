#!/bin/bash
# ============================================================
# Freqtrade Bot - 통합 실행 스크립트
# Usage: ./scripts/run.sh [command]
# Commands: download-data, backtest, backtest-grid, backtest-all,
#           dry-run, dry-run-grid, trade, hyperopt, plot
# ============================================================

set -e

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
USER_DATA="$PROJECT_DIR/user_data"
CONFIG="$USER_DATA/config.json"

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 로그 함수
info() { echo -e "${BLUE}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }

# 공통 페어 목록
PAIRS="BTC/USDT,ETH/USDT,SOL/USDT,BNB/USDT,XRP/USDT"

# freqtrade 명령 실행 확인
check_freqtrade() {
    if ! command -v freqtrade &> /dev/null; then
        error "freqtrade가 설치되지 않았습니다."
        echo "  설치: pip install freqtrade"
        echo "  또는: https://www.freqtrade.io/en/stable/installation/"
        exit 1
    fi
}

# config 파일 존재 확인
check_config() {
    if [ ! -f "$CONFIG" ]; then
        error "config.json을 찾을 수 없습니다: $CONFIG"
        exit 1
    fi
}

# ============================================================
# 명령어 정의
# ============================================================

cmd_download_data() {
    info "데이터 다운로드 시작 (최근 60일, 5m + 1h 타임프레임)"
    freqtrade download-data \
        --config "$CONFIG" \
        --pairs $PAIRS \
        --timeframe 5m 1h \
        --days 60 \
        --datadir "$USER_DATA/data" \
        --exchange binance
    success "데이터 다운로드 완료!"
}

cmd_backtest() {
    info "백테스트 실행: CombinedTA 전략 (최근 30일, 1h)"
    freqtrade backtesting \
        --config "$CONFIG" \
        --strategy CombinedTA \
        --timeframe 1h \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA"
    success "백테스트 완료!"
}

cmd_backtest_grid() {
    info "백테스트 실행: AdaptiveGrid 전략 (최근 30일)"
    freqtrade backtesting \
        --config "$CONFIG" \
        --strategy AdaptiveGrid \
        --timeframe 5m \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA"
    success "백테스트 완료!"
}

cmd_backtest_all() {
    info "전체 전략 백테스트 실행"
    echo "============================================"

    info "[1/2] CombinedTA 전략 (1h)"
    freqtrade backtesting \
        --config "$CONFIG" \
        --strategy CombinedTA \
        --timeframe 1h \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA"

    echo ""
    info "[2/2] AdaptiveGrid 전략 (5m)"
    freqtrade backtesting \
        --config "$CONFIG" \
        --strategy AdaptiveGrid \
        --timeframe 5m \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA"

    echo "============================================"
    success "전체 백테스트 완료!"
}

cmd_dry_run() {
    info "Paper Trading 시작: CombinedTA 전략 (Dry-run 모드)"
    warn "실제 자금은 사용되지 않습니다."
    freqtrade trade \
        --config "$CONFIG" \
        --strategy CombinedTA \
        --userdir "$USER_DATA" \
        --dry-run
}

cmd_dry_run_grid() {
    info "Paper Trading 시작: AdaptiveGrid 전략 (Dry-run 모드)"
    warn "실제 자금은 사용되지 않습니다."
    freqtrade trade \
        --config "$CONFIG" \
        --strategy AdaptiveGrid \
        --userdir "$USER_DATA" \
        --dry-run
}

cmd_trade() {
    CONFIG_PROD="$USER_DATA/config_production.json"

    if [ ! -f "$CONFIG_PROD" ]; then
        error "프로덕션 설정 파일을 찾을 수 없습니다: $CONFIG_PROD"
        exit 1
    fi

    echo ""
    echo -e "${RED}============================================${NC}"
    echo -e "${RED}  *** 경고: 실전 매매 모드 ***${NC}"
    echo -e "${RED}============================================${NC}"
    echo ""
    echo -e "${YELLOW}실제 자금이 사용됩니다!${NC}"
    echo -e "전략: CombinedTA"
    echo -e "거래소: Binance (메인넷)"
    echo -e "설정 파일: ${CONFIG_PROD}"
    echo ""
    read -p "정말로 실전 매매를 시작하시겠습니까? (yes/no): " confirm
    echo ""

    if [ "$confirm" != "yes" ]; then
        warn "실전 매매가 취소되었습니다."
        exit 0
    fi

    read -p "한번 더 확인합니다. 'TRADE'를 입력하세요: " confirm2
    echo ""

    if [ "$confirm2" != "TRADE" ]; then
        warn "실전 매매가 취소되었습니다."
        exit 0
    fi

    info "실전 매매 시작: CombinedTA 전략 (프로덕션)"
    freqtrade trade \
        --config "$CONFIG_PROD" \
        --strategy CombinedTA \
        --userdir "$USER_DATA"
}

cmd_hyperopt() {
    info "하이퍼파라미터 최적화 시작 (100 epochs)"
    freqtrade hyperopt \
        --config "$CONFIG" \
        --strategy CombinedTA \
        --hyperopt-loss SharpeHyperOptLossDaily \
        --epochs 100 \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA" \
        --spaces buy sell roi stoploss trailing
    success "하이퍼파라미터 최적화 완료!"
}

cmd_plot() {
    info "수익 차트 생성 중..."
    freqtrade plot-profit \
        --config "$CONFIG" \
        --strategy CombinedTA \
        --timerange "$(date -v-30d +%Y%m%d)-" \
        --datadir "$USER_DATA/data" \
        --userdir "$USER_DATA"
    success "차트가 user_data/plot/ 디렉토리에 생성되었습니다."
}

# ============================================================
# 도움말
# ============================================================

show_help() {
    echo ""
    echo "Freqtrade Bot - 통합 실행 스크립트"
    echo ""
    echo "Usage: ./scripts/run.sh [command]"
    echo ""
    echo "Commands:"
    echo "  download-data   데이터 다운로드 (5개 페어, 60일, 5m)"
    echo "  backtest        CombinedTA 전략 백테스트 (30일)"
    echo "  backtest-grid   AdaptiveGrid 전략 백테스트 (30일)"
    echo "  backtest-all    전체 전략 백테스트"
    echo "  dry-run         CombinedTA Paper Trading 시작"
    echo "  dry-run-grid    AdaptiveGrid Paper Trading 시작"
    echo "  trade           실전 매매 시작 (주의! 실제 자금 사용)"
    echo "  hyperopt        하이퍼파라미터 최적화 (100 epochs)"
    echo "  plot            수익 차트 생성"
    echo ""
    echo "Examples:"
    echo "  ./scripts/run.sh download-data"
    echo "  ./scripts/run.sh backtest"
    echo "  ./scripts/run.sh dry-run"
    echo ""
}

# ============================================================
# 메인 실행
# ============================================================

check_freqtrade
check_config

case "${1:-}" in
    download-data)  cmd_download_data ;;
    backtest)       cmd_backtest ;;
    backtest-grid)  cmd_backtest_grid ;;
    backtest-all)   cmd_backtest_all ;;
    dry-run)        cmd_dry_run ;;
    dry-run-grid)   cmd_dry_run_grid ;;
    trade)          cmd_trade ;;
    hyperopt)       cmd_hyperopt ;;
    plot)           cmd_plot ;;
    help|--help|-h) show_help ;;
    *)
        error "알 수 없는 명령: ${1:-}"
        show_help
        exit 1
        ;;
esac
