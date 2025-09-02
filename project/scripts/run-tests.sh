#!/bin/bash

# PG-PMC 项目测试运行脚本
# 用于运行所有测试套件

set -e  # 遇到错误时退出

echo "=== PG-PMC 项目测试套件 ==="
echo "开始时间: $(date)"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 函数：打印带颜色的消息
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否在项目根目录
if [ ! -f "pytest.ini" ] || [ ! -f "frontend/package.json" ]; then
    print_error "请在项目根目录运行此脚本"
    exit 1
fi

# 解析命令行参数
RUN_BACKEND=true
RUN_FRONTEND=true
RUN_COVERAGE=true
RUN_LINT=false
TEST_TYPE="all"
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --backend-only)
            RUN_BACKEND=true
            RUN_FRONTEND=false
            shift
            ;;
        --frontend-only)
            RUN_BACKEND=false
            RUN_FRONTEND=true
            shift
            ;;
        --no-coverage)
            RUN_COVERAGE=false
            shift
            ;;
        --lint)
            RUN_LINT=true
            shift
            ;;
        --unit)
            TEST_TYPE="unit"
            shift
            ;;
        --integration)
            TEST_TYPE="integration"
            shift
            ;;
        --e2e)
            TEST_TYPE="e2e"
            shift
            ;;
        --verbose|-v)
            VERBOSE=true
            shift
            ;;
        --help|-h)
            echo "用法: $0 [选项]"
            echo "选项:"
            echo "  --backend-only    仅运行后端测试"
            echo "  --frontend-only   仅运行前端测试"
            echo "  --no-coverage     跳过覆盖率报告"
            echo "  --lint           运行代码检查"
            echo "  --unit           仅运行单元测试"
            echo "  --integration    仅运行集成测试"
            echo "  --e2e            仅运行E2E测试"
            echo "  --verbose, -v    详细输出"
            echo "  --help, -h       显示此帮助信息"
            exit 0
            ;;
        *)
            print_error "未知选项: $1"
            exit 1
            ;;
    esac
done

# 创建测试结果目录
mkdir -p test-results
mkdir -p coverage

# 总体测试结果
OVERALL_SUCCESS=true

# 运行代码检查
if [ "$RUN_LINT" = true ]; then
    print_status "运行代码检查..."
    
    if [ "$RUN_BACKEND" = true ]; then
        print_status "检查后端代码..."
        if command -v flake8 &> /dev/null; then
            flake8 backend/ tests/ --max-line-length=88 --extend-ignore=E203,W503 || {
                print_error "后端代码检查失败"
                OVERALL_SUCCESS=false
            }
        else
            print_warning "flake8 未安装，跳过后端代码检查"
        fi
        
        if command -v black &> /dev/null; then
            black --check backend/ tests/ || {
                print_error "后端代码格式检查失败"
                OVERALL_SUCCESS=false
            }
        else
            print_warning "black 未安装，跳过后端代码格式检查"
        fi
    fi
    
    if [ "$RUN_FRONTEND" = true ]; then
        print_status "检查前端代码..."
        cd frontend
        npm run lint || {
            print_error "前端代码检查失败"
            OVERALL_SUCCESS=false
        }
        cd ..
    fi
fi

# 运行后端测试
if [ "$RUN_BACKEND" = true ]; then
    print_status "运行后端测试..."
    
    # 激活虚拟环境（如果存在）
    if [ -d ".venv" ]; then
        source .venv/bin/activate || source .venv/Scripts/activate
    fi
    
    # 构建pytest命令
    PYTEST_CMD="pytest"
    
    if [ "$VERBOSE" = true ]; then
        PYTEST_CMD="$PYTEST_CMD -v"
    fi
    
    if [ "$RUN_COVERAGE" = true ]; then
        PYTEST_CMD="$PYTEST_CMD --cov=backend --cov=tests --cov-report=html:coverage/backend --cov-report=xml:coverage/backend.xml --cov-report=term"
    fi
    
    # 根据测试类型添加标记
    case $TEST_TYPE in
        "unit")
            PYTEST_CMD="$PYTEST_CMD -m unit"
            ;;
        "integration")
            PYTEST_CMD="$PYTEST_CMD -m integration"
            ;;
        "e2e")
            PYTEST_CMD="$PYTEST_CMD -m e2e"
            ;;
    esac
    
    # 添加JUnit XML输出
    PYTEST_CMD="$PYTEST_CMD --junit-xml=test-results/backend-results.xml"
    
    print_status "执行命令: $PYTEST_CMD"
    
    if eval $PYTEST_CMD; then
        print_success "后端测试通过"
    else
        print_error "后端测试失败"
        OVERALL_SUCCESS=false
    fi
fi

# 运行前端测试
if [ "$RUN_FRONTEND" = true ]; then
    print_status "运行前端测试..."
    
    cd frontend
    
    # 检查依赖是否安装
    if [ ! -d "node_modules" ]; then
        print_status "安装前端依赖..."
        npm install
    fi
    
    # 构建Jest命令
    JEST_CMD="npm test"
    
    if [ "$RUN_COVERAGE" = true ]; then
        JEST_CMD="$JEST_CMD -- --coverage --coverageDirectory=../coverage/frontend"
    else
        JEST_CMD="$JEST_CMD -- --watchAll=false"
    fi
    
    if [ "$VERBOSE" = true ]; then
        JEST_CMD="$JEST_CMD --verbose"
    fi
    
    # 根据测试类型过滤
    case $TEST_TYPE in
        "unit")
            JEST_CMD="$JEST_CMD --testPathIgnorePatterns=e2e"
            ;;
        "integration")
            JEST_CMD="$JEST_CMD --testPathPattern=integration"
            ;;
        "e2e")
            JEST_CMD="$JEST_CMD --testPathPattern=e2e"
            ;;
    esac
    
    # 添加JUnit输出
    JEST_CMD="$JEST_CMD --reporters=default --reporters=jest-junit"
    export JEST_JUNIT_OUTPUT_DIR="../test-results"
    export JEST_JUNIT_OUTPUT_NAME="frontend-results.xml"
    
    print_status "执行命令: $JEST_CMD"
    
    if eval $JEST_CMD; then
        print_success "前端测试通过"
    else
        print_error "前端测试失败"
        OVERALL_SUCCESS=false
    fi
    
    cd ..
fi

# 生成测试报告摘要
print_status "生成测试报告摘要..."

REPORT_FILE="test-results/test-summary.txt"
echo "PG-PMC 项目测试报告" > $REPORT_FILE
echo "生成时间: $(date)" >> $REPORT_FILE
echo "" >> $REPORT_FILE

if [ "$RUN_BACKEND" = true ]; then
    echo "后端测试结果:" >> $REPORT_FILE
    if [ -f "test-results/backend-results.xml" ]; then
        # 解析XML结果（简单版本）
        echo "  - 详细结果请查看 test-results/backend-results.xml" >> $REPORT_FILE
    fi
    echo "" >> $REPORT_FILE
fi

if [ "$RUN_FRONTEND" = true ]; then
    echo "前端测试结果:" >> $REPORT_FILE
    if [ -f "test-results/frontend-results.xml" ]; then
        echo "  - 详细结果请查看 test-results/frontend-results.xml" >> $REPORT_FILE
    fi
    echo "" >> $REPORT_FILE
fi

if [ "$RUN_COVERAGE" = true ]; then
    echo "覆盖率报告:" >> $REPORT_FILE
    if [ -d "coverage" ]; then
        echo "  - HTML报告: coverage/index.html" >> $REPORT_FILE
        echo "  - XML报告: coverage/*.xml" >> $REPORT_FILE
    fi
    echo "" >> $REPORT_FILE
fi

# 显示结果
echo ""
print_status "测试完成!"
echo ""

if [ "$OVERALL_SUCCESS" = true ]; then
    print_success "所有测试通过! ✅"
    echo ""
    print_status "测试报告已生成: $REPORT_FILE"
    
    if [ "$RUN_COVERAGE" = true ] && [ -d "coverage" ]; then
        print_status "覆盖率报告: coverage/index.html"
    fi
    
    exit 0
else
    print_error "部分测试失败! ❌"
    echo ""
    print_status "请查看上述错误信息和测试报告"
    print_status "测试报告: $REPORT_FILE"
    
    exit 1
fi