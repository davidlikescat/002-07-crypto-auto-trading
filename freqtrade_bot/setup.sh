#!/usr/bin/env bash
# =============================================================================
# Freqtrade Bot - Setup & Installation Script
# Freqtrade 봇 - 설치 및 환경 구성 스크립트
#
# This script automates the full setup of a Freqtrade trading bot environment.
# 이 스크립트는 Freqtrade 트레이딩 봇 환경의 전체 설치를 자동화합니다.
#
# Usage / 사용법:
#   chmod +x setup.sh
#   ./setup.sh
#
# Requirements / 필수 사항:
#   - Python 3.11 or higher / Python 3.11 이상
#   - pip (comes with Python)
#   - Internet connection / 인터넷 연결
# =============================================================================

set -euo pipefail  # Exit on error, undefined vars, pipe failures / 에러 발생 시 즉시 종료

# --- Color codes for terminal output / 터미널 출력 색상 코드 ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color / 색상 초기화

# --- Helper functions / 헬퍼 함수 ---

# Print an info message / 정보 메시지 출력
info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Print a success message / 성공 메시지 출력
success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

# Print a warning message / 경고 메시지 출력
warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Print an error message and exit / 에러 메시지 출력 후 종료
error_exit() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
    exit 1
}

# --- Determine project root directory / 프로젝트 루트 디렉토리 결정 ---
# The script runs from wherever it is located.
# 스크립트가 위치한 디렉토리를 프로젝트 루트로 사용합니다.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${SCRIPT_DIR}"
VENV_DIR="${PROJECT_DIR}/.venv"

echo ""
echo -e "${CYAN}=========================================${NC}"
echo -e "${CYAN}  Freqtrade Bot Setup / 봇 설치 시작     ${NC}"
echo -e "${CYAN}=========================================${NC}"
echo ""
info "Project directory / 프로젝트 디렉토리: ${PROJECT_DIR}"
echo ""

# =============================================================================
# STEP 1: Check Python version / 파이썬 버전 확인
# =============================================================================
info "Step 1/6: Checking Python version... / 파이썬 버전 확인 중..."

# Try versioned python first (3.13, 3.12, 3.11), then python3, then python
# 버전 지정 python을 먼저 시도 (3.13 → 3.12 → 3.11), 그 다음 python3, python
PYTHON_CMD=""
for cmd in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$cmd" &> /dev/null; then
        # Check if this version is 3.11+
        _ver=$("$cmd" --version 2>&1 | awk '{print $2}')
        _major=$(echo "$_ver" | cut -d. -f1)
        _minor=$(echo "$_ver" | cut -d. -f2)
        if [[ "$_major" -ge 3 ]] && [[ "$_minor" -ge 11 ]]; then
            PYTHON_CMD="$cmd"
            break
        fi
    fi
done

if [[ -z "${PYTHON_CMD}" ]]; then
    error_exit "Python 3.11+ is not installed. Please install Python 3.11+
    Python 3.11 이상이 설치되지 않았습니다.
    Download / 다운로드: https://www.python.org/downloads/"
fi

# Extract and validate the version / 버전 추출 및 검증
PYTHON_VERSION=$("${PYTHON_CMD}" --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo "${PYTHON_VERSION}" | cut -d. -f1)
PYTHON_MINOR=$(echo "${PYTHON_VERSION}" | cut -d. -f2)

if [[ "${PYTHON_MAJOR}" -lt 3 ]] || { [[ "${PYTHON_MAJOR}" -eq 3 ]] && [[ "${PYTHON_MINOR}" -lt 11 ]]; }; then
    error_exit "Python 3.11+ is required. Found: ${PYTHON_VERSION}
    Python 3.11 이상이 필요합니다. 현재 버전: ${PYTHON_VERSION}
    Download / 다운로드: https://www.python.org/downloads/"
fi

success "Python ${PYTHON_VERSION} detected (using: ${PYTHON_CMD})"

# =============================================================================
# STEP 2: Create virtual environment / 가상 환경 생성
# =============================================================================
info "Step 2/6: Creating virtual environment... / 가상 환경 생성 중..."

if [[ -d "${VENV_DIR}" ]]; then
    warn "Virtual environment already exists at ${VENV_DIR}"
    warn "가상 환경이 이미 존재합니다: ${VENV_DIR}"
    read -r -p "  Recreate it? (y/N) / 다시 생성할까요? (y/N): " RECREATE
    if [[ "${RECREATE}" =~ ^[Yy]$ ]]; then
        info "Removing existing virtual environment... / 기존 가상 환경 삭제 중..."
        rm -rf "${VENV_DIR}"
        "${PYTHON_CMD}" -m venv "${VENV_DIR}"
        success "Virtual environment recreated. / 가상 환경을 다시 생성했습니다."
    else
        info "Keeping existing virtual environment. / 기존 가상 환경을 유지합니다."
    fi
else
    "${PYTHON_CMD}" -m venv "${VENV_DIR}"
    success "Virtual environment created at ${VENV_DIR}"
    success "가상 환경 생성 완료: ${VENV_DIR}"
fi

# Activate the virtual environment / 가상 환경 활성화
info "Activating virtual environment... / 가상 환경 활성화 중..."
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
success "Virtual environment activated. / 가상 환경 활성화 완료."

# =============================================================================
# STEP 3: Upgrade pip and install Freqtrade / pip 업그레이드 및 Freqtrade 설치
# =============================================================================
info "Step 3/6: Upgrading pip and installing Freqtrade... / pip 업그레이드 및 Freqtrade 설치 중..."

pip install --upgrade pip setuptools wheel 2>&1 | tail -1
success "pip/setuptools/wheel upgraded. / pip/setuptools/wheel 업그레이드 완료."

info "Installing Freqtrade (this may take a few minutes)..."
info "Freqtrade 설치 중 (몇 분 소요될 수 있습니다)..."

if pip install freqtrade 2>&1 | tail -5; then
    success "Freqtrade installed successfully. / Freqtrade 설치 완료."
else
    error_exit "Failed to install Freqtrade. Check the error messages above.
    Freqtrade 설치에 실패했습니다. 위의 에러 메시지를 확인해주세요."
fi

# =============================================================================
# STEP 4: Install additional dependencies / 추가 의존성 설치
# =============================================================================
info "Step 4/6: Installing additional dependencies... / 추가 의존성 설치 중..."

# TA-Lib requires the C library to be installed first.
# TA-Lib은 C 라이브러리가 먼저 설치되어 있어야 합니다.
info "Attempting to install TA-Lib Python wrapper..."
info "TA-Lib 파이썬 래퍼 설치 시도 중..."

if pip install TA-Lib 2>&1 | tail -3; then
    success "TA-Lib installed. / TA-Lib 설치 완료."
else
    warn "TA-Lib installation failed. The C library may not be installed."
    warn "TA-Lib 설치 실패. C 라이브러리가 설치되지 않았을 수 있습니다."
    echo ""
    echo -e "${YELLOW}  To install the TA-Lib C library / TA-Lib C 라이브러리 설치 방법:${NC}"
    echo ""
    echo "  [macOS - Homebrew]"
    echo "    brew install ta-lib"
    echo ""
    echo "  [Ubuntu/Debian]"
    echo "    sudo apt-get install -y build-essential"
    echo "    wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz"
    echo "    tar -xzf ta-lib-0.4.0-src.tar.gz && cd ta-lib/"
    echo "    ./configure --prefix=/usr && make && sudo make install"
    echo ""
    echo -e "${YELLOW}  After installing the C library, run: pip install TA-Lib${NC}"
    echo -e "${YELLOW}  C 라이브러리 설치 후 다시 실행하세요: pip install TA-Lib${NC}"
    echo ""
fi

# Install the rest from requirements.txt if it exists, otherwise install individually.
# requirements.txt가 있으면 그걸 사용하고, 없으면 개별 설치합니다.
REQUIREMENTS_FILE="${PROJECT_DIR}/requirements.txt"

if [[ -f "${REQUIREMENTS_FILE}" ]]; then
    info "Installing from requirements.txt... / requirements.txt에서 설치 중..."
    if pip install -r "${REQUIREMENTS_FILE}" 2>&1 | tail -5; then
        success "All requirements installed. / 모든 의존성 설치 완료."
    else
        warn "Some packages from requirements.txt may have failed."
        warn "requirements.txt의 일부 패키지 설치가 실패했을 수 있습니다."
    fi
else
    warn "requirements.txt not found. Installing packages individually..."
    warn "requirements.txt를 찾을 수 없습니다. 개별 패키지 설치 중..."

    PACKAGES=("pandas-ta" "lightgbm" "quantstats" "python-telegram-bot")
    for pkg in "${PACKAGES[@]}"; do
        info "  Installing ${pkg}..."
        if pip install "${pkg}" 2>&1 | tail -1; then
            success "  ${pkg} installed."
        else
            warn "  Failed to install ${pkg}. You can install it later manually."
            warn "  ${pkg} 설치 실패. 나중에 수동으로 설치할 수 있습니다."
        fi
    done
fi

# =============================================================================
# STEP 5: Initialize Freqtrade user directory / Freqtrade 유저 디렉토리 초기화
# =============================================================================
info "Step 5/6: Initializing Freqtrade user directory... / Freqtrade 유저 디렉토리 초기화 중..."

USER_DATA_DIR="${PROJECT_DIR}/user_data"

if [[ -d "${USER_DATA_DIR}" ]]; then
    # Check if it already has config / 기존 설정이 있는지 확인
    if [[ -f "${USER_DATA_DIR}/../config.json" ]] || [[ -f "${PROJECT_DIR}/config.json" ]]; then
        info "user_data directory and config already exist. Skipping initialization."
        info "user_data 디렉토리와 설정이 이미 존재합니다. 초기화를 건너뜁니다."
    else
        info "user_data exists but no config found. Running freqtrade create-userdir..."
        info "user_data는 있지만 설정이 없습니다. freqtrade create-userdir 실행 중..."
        freqtrade create-userdir --userdir "${USER_DATA_DIR}" 2>&1 || true
    fi
else
    info "Creating user_data directory structure..."
    info "user_data 디렉토리 구조 생성 중..."
    freqtrade create-userdir --userdir "${USER_DATA_DIR}" 2>&1 || true
fi

# Ensure essential subdirectories exist / 필수 하위 디렉토리 보장
SUBDIRS=("strategies" "data" "logs" "backtest_results" "hyperopt_results" "notebooks" "plot")
for subdir in "${SUBDIRS[@]}"; do
    mkdir -p "${USER_DATA_DIR}/${subdir}"
done
success "User directory structure ready. / 유저 디렉토리 구조 준비 완료."

# =============================================================================
# STEP 6: Verify installation / 설치 검증
# =============================================================================
info "Step 6/6: Verifying installation... / 설치 검증 중..."

if freqtrade --version 2>&1; then
    success "Freqtrade is working! / Freqtrade가 정상 작동합니다!"
else
    warn "Could not verify Freqtrade. It may still work after reactivating the venv."
    warn "Freqtrade 검증 실패. 가상 환경 재활성화 후 다시 시도해보세요."
fi

# =============================================================================
# Done! Print summary and next steps / 완료! 요약 및 다음 단계 출력
# =============================================================================
echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}  Setup Complete! / 설치 완료!            ${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "${CYAN}Project directory / 프로젝트 디렉토리:${NC}"
echo "  ${PROJECT_DIR}"
echo ""
echo -e "${CYAN}Virtual environment / 가상 환경:${NC}"
echo "  ${VENV_DIR}"
echo ""
echo -e "${CYAN}Directory structure / 디렉토리 구조:${NC}"
echo "  freqtrade_bot/"
echo "  ├── .venv/                  # Virtual environment / 가상 환경"
echo "  ├── setup.sh                # This script / 이 스크립트"
echo "  ├── requirements.txt        # Python dependencies / 의존성 목록"
echo "  ├── config.json             # Bot config (create next) / 봇 설정"
echo "  └── user_data/"
echo "      ├── strategies/         # Trading strategies / 매매 전략"
echo "      ├── data/               # Downloaded candle data / 다운로드된 캔들 데이터"
echo "      ├── logs/               # Bot logs / 봇 로그"
echo "      ├── backtest_results/   # Backtesting output / 백테스트 결과"
echo "      ├── hyperopt_results/   # Hyperopt output / 하이퍼옵트 결과"
echo "      ├── notebooks/          # Jupyter notebooks / 주피터 노트북"
echo "      └── plot/               # Chart plots / 차트 그래프"
echo ""
echo -e "${CYAN}Next steps / 다음 단계:${NC}"
echo ""
echo "  1. Activate the virtual environment / 가상 환경 활성화:"
echo -e "     ${YELLOW}source ${VENV_DIR}/bin/activate${NC}"
echo ""
echo "  2. Create a config file / 설정 파일 생성:"
echo -e "     ${YELLOW}freqtrade new-config --config ${PROJECT_DIR}/config.json${NC}"
echo ""
echo "  3. Create a new strategy / 새 전략 생성:"
echo -e "     ${YELLOW}freqtrade new-strategy --strategy MyStrategy --userdir ${USER_DATA_DIR}${NC}"
echo ""
echo "  4. Download historical data for backtesting / 백테스트용 과거 데이터 다운로드:"
echo -e "     ${YELLOW}freqtrade download-data --exchange binance --pairs BTC/USDT ETH/USDT --timerange 20240101- --timeframe 1h 5m${NC}"
echo ""
echo "  5. Run a backtest / 백테스트 실행:"
echo -e "     ${YELLOW}freqtrade backtesting --strategy MyStrategy --timerange 20240101-20240601 --timeframe 1h${NC}"
echo ""
echo "  6. Start dry-run trading / 드라이런(모의) 트레이딩 시작:"
echo -e "     ${YELLOW}freqtrade trade --strategy MyStrategy --config ${PROJECT_DIR}/config.json${NC}"
echo ""
echo -e "${CYAN}Documentation / 문서:${NC}"
echo "  https://www.freqtrade.io/en/stable/"
echo ""
echo -e "${GREEN}Happy trading! / 성공적인 트레이딩을 기원합니다!${NC}"
echo ""
