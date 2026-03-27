@echo off
REM 诊断推理链逆向重建与偏离检测系统 - Windows 快速启动脚本
REM encoding: UTF-8

echo ================================================
echo   诊断推理链逆向重建与偏离检测系统 - 快速启动
echo ================================================
echo.

REM 检查 Python
echo [1/5] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo   错误: 未找到 Python，请先安装 Python 3.9+
    exit /b 1
)
for /f "delims=" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo   OK: %PYTHON_VERSION%

REM 检查 pip
echo [2/5] 检查 pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo   错误: 未找到 pip，请先安装 pip
    exit /b 1
)
echo   OK: pip 可用

REM 安装 Python 依赖
echo [3/5] 安装 Python 依赖...
python -m pip install -r requirements.txt -q
if errorlevel 1 (
    echo   错误: 依赖安装失败
    exit /b 1
)
echo   OK: Python 依赖安装完成

REM 安装 Node.js CLI 依赖（可选）
echo [4/5] 检查 Node.js CLI 依赖（可选）...
where node >nul 2>&1
if errorlevel 1 (
    echo   跳过: Node.js 未安装
) else (
    where npm >nul 2>&1
    if not errorlevel 1 (
        cd cli
        call npm install -q
        cd ..
        echo   OK: Node.js CLI 依赖安装完成
    ) else (
        echo   跳过: npm 未安装
    )
)

REM 运行示例
echo [5/5] 运行示例分析...
echo.

if exist "data\sample_cases\sample_case_1.json" (
    echo ================================================
    echo   运行示例分析（社区获得性肺炎）
    echo ================================================
    echo.

    python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --format markdown

    if errorlevel 1 (
        echo.
        echo   注意: 示例分析遇到问题，可能需要配置 API 密钥
        echo   详情请查看上方错误信息
    )
) else (
    echo   跳过: 未找到示例病历文件
)

echo.
echo ================================================
echo   快速开始使用
echo ================================================
echo.
echo   基本用法:
echo.
echo     # 分析病历文件
echo     python -m src.cli --input ^<病历文件^> --guideline ^<指南ID^>
echo.
echo     # 从文本分析
echo     python -m src.cli --text "主诉：..." --guideline GL-001
echo.
echo     # 批量处理
echo     python -m src.cli --batch ^<目录^> --guideline GL-001
echo.
echo     # 查看帮助
echo     python -m src.cli --help
echo.
echo   详细文档请参考:
echo     docs\usage.md   - 详细使用说明
echo     docs\examples.md - 使用示例
echo.

echo ================================================
echo   设置完成！
echo ================================================
echo.

pause
