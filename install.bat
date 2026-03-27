@echo off
rem diagnostic-reasoning-chain 安装脚本 (Windows)

setlocal enabledelayedexpansion

set "PROJECT_DIR=%~dp0"
cd /d "%PROJECT_DIR%"

echo ==========================================
echo   诊断推理链分析系统 - 依赖安装
echo ==========================================
echo.

rem 检测 Python 版本
:check_python
where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    exit /b 1
)

for /f "delims=" %%i in ('python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"') do set PYTHON_VERSION=%%i
echo [信息] 检测到 Python %PYTHON_VERSION%

python -c "sys.exit(0 if sys.version_info >= (3, 8) else 1)"
if %ERRORLEVEL% neq 0 (
    echo [错误] 需要 Python 3.8 或更高版本
    exit /b 1
)

rem 创建虚拟环境
:create_venv
echo.
echo [步骤] 创建虚拟环境...

if exist "venv" (
    set /p confirm="虚拟环境 venv 已存在，是否删除并重新创建? (y/N): "
    if /i "!confirm!"=="y" (
        rmdir /s /q venv
        python -m venv venv
        echo [信息] 虚拟环境已重新创建
    ) else (
        echo [信息] 使用现有虚拟环境
    )
) else (
    python -m venv venv
    echo [信息] 虚拟环境已创建
)

rem 安装 Python 依赖
:install_deps
echo.
echo [步骤] 安装 Python 依赖...

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    pip install --upgrade pip
)

pip install -r requirements.txt
if %ERRORLEVEL% neq 0 (
    echo [错误] 依赖安装失败
    exit /b 1
)
echo [信息] Python 依赖安装完成

rem 验证安装
:verify
echo.
echo [步骤] 验证安装...

python -c "import openai, anthropic, pydantic, dotenv, click, rich, typer, yaml, jsonschema, loguru, pytest" >nul 2>nul
if %ERRORLEVEL% equ 0 (
    echo [信息] 所有 Python 依赖验证通过
) else (
    echo [错误] 部分依赖验证失败，请检查错误信息
    exit /b 1
)

rem 主流程
:main
echo.
echo ==========================================
echo   安装完成!
echo ==========================================
echo.
echo 使用方法:
echo   venv\Scripts\activate.bat  :: 激活虚拟环境
echo   python -m src.cli --help    :: 查看 CLI 帮助
echo.

endlocal