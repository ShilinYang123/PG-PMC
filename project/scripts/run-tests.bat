@echo off
setlocal enabledelayedexpansion

REM PG-PMC 项目测试运行脚本 (Windows版本)
REM 用于运行所有测试套件

echo === PG-PMC 项目测试套件 ===
echo 开始时间: %date% %time%
echo.

REM 检查是否在项目根目录
if not exist "pytest.ini" (
    echo [ERROR] 请在项目根目录运行此脚本
    exit /b 1
)
if not exist "frontend\package.json" (
    echo [ERROR] 请在项目根目录运行此脚本
    exit /b 1
)

REM 默认参数
set RUN_BACKEND=true
set RUN_FRONTEND=true
set RUN_COVERAGE=true
set RUN_LINT=false
set TEST_TYPE=all
set VERBOSE=false
set OVERALL_SUCCESS=true

REM 解析命令行参数
:parse_args
if "%~1"=="" goto end_parse
if "%~1"=="--backend-only" (
    set RUN_BACKEND=true
    set RUN_FRONTEND=false
    shift
    goto parse_args
)
if "%~1"=="--frontend-only" (
    set RUN_BACKEND=false
    set RUN_FRONTEND=true
    shift
    goto parse_args
)
if "%~1"=="--no-coverage" (
    set RUN_COVERAGE=false
    shift
    goto parse_args
)
if "%~1"=="--lint" (
    set RUN_LINT=true
    shift
    goto parse_args
)
if "%~1"=="--unit" (
    set TEST_TYPE=unit
    shift
    goto parse_args
)
if "%~1"=="--integration" (
    set TEST_TYPE=integration
    shift
    goto parse_args
)
if "%~1"=="--e2e" (
    set TEST_TYPE=e2e
    shift
    goto parse_args
)
if "%~1"=="--verbose" (
    set VERBOSE=true
    shift
    goto parse_args
)
if "%~1"=="-v" (
    set VERBOSE=true
    shift
    goto parse_args
)
if "%~1"=="--help" goto show_help
if "%~1"=="-h" goto show_help
echo [ERROR] 未知选项: %~1
exit /b 1

:show_help
echo 用法: %0 [选项]
echo 选项:
echo   --backend-only    仅运行后端测试
echo   --frontend-only   仅运行前端测试
echo   --no-coverage     跳过覆盖率报告
echo   --lint           运行代码检查
echo   --unit           仅运行单元测试
echo   --integration    仅运行集成测试
echo   --e2e            仅运行E2E测试
echo   --verbose, -v    详细输出
echo   --help, -h       显示此帮助信息
exit /b 0

:end_parse

REM 创建测试结果目录
if not exist "test-results" mkdir test-results
if not exist "coverage" mkdir coverage

REM 运行代码检查
if "%RUN_LINT%"=="true" (
    echo [INFO] 运行代码检查...
    
    if "%RUN_BACKEND%"=="true" (
        echo [INFO] 检查后端代码...
        
        REM 检查flake8
        flake8 --version >nul 2>&1
        if !errorlevel! equ 0 (
            flake8 backend\ tests\ --max-line-length=88 --extend-ignore=E203,W503
            if !errorlevel! neq 0 (
                echo [ERROR] 后端代码检查失败
                set OVERALL_SUCCESS=false
            )
        ) else (
            echo [WARNING] flake8 未安装，跳过后端代码检查
        )
        
        REM 检查black
        black --version >nul 2>&1
        if !errorlevel! equ 0 (
            black --check backend\ tests\
            if !errorlevel! neq 0 (
                echo [ERROR] 后端代码格式检查失败
                set OVERALL_SUCCESS=false
            )
        ) else (
            echo [WARNING] black 未安装，跳过后端代码格式检查
        )
    )
    
    if "%RUN_FRONTEND%"=="true" (
        echo [INFO] 检查前端代码...
        cd frontend
        npm run lint
        if !errorlevel! neq 0 (
            echo [ERROR] 前端代码检查失败
            set OVERALL_SUCCESS=false
        )
        cd ..
    )
)

REM 运行后端测试
if "%RUN_BACKEND%"=="true" (
    echo [INFO] 运行后端测试...
    
    REM 激活虚拟环境（如果存在）
    if exist ".venv\Scripts\activate.bat" (
        call .venv\Scripts\activate.bat
    )
    
    REM 构建pytest命令
    set PYTEST_CMD=pytest
    
    if "%VERBOSE%"=="true" (
        set PYTEST_CMD=!PYTEST_CMD! -v
    )
    
    if "%RUN_COVERAGE%"=="true" (
        set PYTEST_CMD=!PYTEST_CMD! --cov=backend --cov=tests --cov-report=html:coverage/backend --cov-report=xml:coverage/backend.xml --cov-report=term
    )
    
    REM 根据测试类型添加标记
    if "%TEST_TYPE%"=="unit" (
        set PYTEST_CMD=!PYTEST_CMD! -m unit
    )
    if "%TEST_TYPE%"=="integration" (
        set PYTEST_CMD=!PYTEST_CMD! -m integration
    )
    if "%TEST_TYPE%"=="e2e" (
        set PYTEST_CMD=!PYTEST_CMD! -m e2e
    )
    
    REM 添加JUnit XML输出
    set PYTEST_CMD=!PYTEST_CMD! --junit-xml=test-results/backend-results.xml
    
    echo [INFO] 执行命令: !PYTEST_CMD!
    
    !PYTEST_CMD!
    if !errorlevel! equ 0 (
        echo [SUCCESS] 后端测试通过
    ) else (
        echo [ERROR] 后端测试失败
        set OVERALL_SUCCESS=false
    )
)

REM 运行前端测试
if "%RUN_FRONTEND%"=="true" (
    echo [INFO] 运行前端测试...
    
    cd frontend
    
    REM 检查依赖是否安装
    if not exist "node_modules" (
        echo [INFO] 安装前端依赖...
        npm install
    )
    
    REM 构建Jest命令
    set JEST_CMD=npm test
    
    if "%RUN_COVERAGE%"=="true" (
        set JEST_CMD=!JEST_CMD! -- --coverage --coverageDirectory=../coverage/frontend
    ) else (
        set JEST_CMD=!JEST_CMD! -- --watchAll=false
    )
    
    if "%VERBOSE%"=="true" (
        set JEST_CMD=!JEST_CMD! --verbose
    )
    
    REM 根据测试类型过滤
    if "%TEST_TYPE%"=="unit" (
        set JEST_CMD=!JEST_CMD! --testPathIgnorePatterns=e2e
    )
    if "%TEST_TYPE%"=="integration" (
        set JEST_CMD=!JEST_CMD! --testPathPattern=integration
    )
    if "%TEST_TYPE%"=="e2e" (
        set JEST_CMD=!JEST_CMD! --testPathPattern=e2e
    )
    
    REM 添加JUnit输出
    set JEST_CMD=!JEST_CMD! --reporters=default --reporters=jest-junit
    set JEST_JUNIT_OUTPUT_DIR=../test-results
    set JEST_JUNIT_OUTPUT_NAME=frontend-results.xml
    
    echo [INFO] 执行命令: !JEST_CMD!
    
    !JEST_CMD!
    if !errorlevel! equ 0 (
        echo [SUCCESS] 前端测试通过
    ) else (
        echo [ERROR] 前端测试失败
        set OVERALL_SUCCESS=false
    )
    
    cd ..
)

REM 生成测试报告摘要
echo [INFO] 生成测试报告摘要...

set REPORT_FILE=test-results\test-summary.txt
echo PG-PMC 项目测试报告 > %REPORT_FILE%
echo 生成时间: %date% %time% >> %REPORT_FILE%
echo. >> %REPORT_FILE%

if "%RUN_BACKEND%"=="true" (
    echo 后端测试结果: >> %REPORT_FILE%
    if exist "test-results\backend-results.xml" (
        echo   - 详细结果请查看 test-results\backend-results.xml >> %REPORT_FILE%
    )
    echo. >> %REPORT_FILE%
)

if "%RUN_FRONTEND%"=="true" (
    echo 前端测试结果: >> %REPORT_FILE%
    if exist "test-results\frontend-results.xml" (
        echo   - 详细结果请查看 test-results\frontend-results.xml >> %REPORT_FILE%
    )
    echo. >> %REPORT_FILE%
)

if "%RUN_COVERAGE%"=="true" (
    echo 覆盖率报告: >> %REPORT_FILE%
    if exist "coverage" (
        echo   - HTML报告: coverage\index.html >> %REPORT_FILE%
        echo   - XML报告: coverage\*.xml >> %REPORT_FILE%
    )
    echo. >> %REPORT_FILE%
)

REM 显示结果
echo.
echo [INFO] 测试完成!
echo.

if "%OVERALL_SUCCESS%"=="true" (
    echo [SUCCESS] 所有测试通过! ✅
    echo.
    echo [INFO] 测试报告已生成: %REPORT_FILE%
    
    if "%RUN_COVERAGE%"=="true" (
        if exist "coverage" (
            echo [INFO] 覆盖率报告: coverage\index.html
        )
    )
    
    exit /b 0
) else (
    echo [ERROR] 部分测试失败! ❌
    echo.
    echo [INFO] 请查看上述错误信息和测试报告
    echo [INFO] 测试报告: %REPORT_FILE%
    
    exit /b 1
)