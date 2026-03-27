#!/bin/bash
# diagnostic-reasoning-chain 安装脚本 (Linux/Mac)

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "=========================================="
echo "  诊断推理链分析系统 - 依赖安装"
echo "=========================================="
echo ""

# 检测 Python 版本
check_python() {
    if ! command -v python3 &> /dev/null; then
        echo "[错误] 未检测到 Python3，请先安装 Python 3.8+"
        exit 1
    fi

    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    echo "[信息] 检测到 Python $PYTHON_VERSION"

    if [[ $(echo "$PYTHON_VERSION < 3.8" | bc) -eq 1 ]]; then
        echo "[错误] 需要 Python 3.8 或更高版本"
        exit 1
    fi
}

# 创建虚拟环境
create_venv() {
    echo ""
    echo "[步骤] 创建虚拟环境..."

    if [ -d "venv" ]; then
        read -p "虚拟环境 venv 已存在，是否删除并重新创建? (y/N): " confirm
        if [[ "$confirm" =~ ^[Yy]$ ]]; then
            rm -rf venv
            python3 -m venv venv
            echo "[信息] 虚拟环境已重新创建"
        else
            echo "[信息] 使用现有虚拟环境"
        fi
    else
        python3 -m venv venv
        echo "[信息] 虚拟环境已创建"
    fi
}

# 激活虚拟环境
activate_venv() {
    echo ""
    echo "[步骤] 激活虚拟环境..."

    if [ -f "venv/bin/activate" ]; then
        source venv/bin/activate
        echo "[信息] 虚拟环境已激活 (venv)"
    else
        echo "[警告] 虚拟环境激活失败，将使用系统 Python"
    fi
}

# 安装 Python 依赖
install_dependencies() {
    echo ""
    echo "[步骤] 安装 Python 依赖..."

    if [ -f "venv/bin/activate" ]; then
        pip install --upgrade pip
    fi

    pip install -r requirements.txt
    echo "[信息] Python 依赖安装完成"
}

# 验证安装
verify_installation() {
    echo ""
    echo "[步骤] 验证安装..."

    python3 -c "import openai, anthropic, pydantic, dotenv, click, rich, typer, yaml, jsonschema, loguru, pytest" 2>/dev/null && {
        echo "[信息] 所有 Python 依赖验证通过"
    } || {
        echo "[错误] 部分依赖验证失败，请检查错误信息"
        exit 1
    }
}

# 主流程
main() {
    check_python
    create_venv
    activate_venv
    install_dependencies
    verify_installation

    echo ""
    echo "=========================================="
    echo "  安装完成!"
    echo "=========================================="
    echo ""
    echo "使用方法:"
    echo "  source venv/bin/activate  # 激活虚拟环境"
    echo "  python -m src.cli --help  # 查看 CLI 帮助"
    echo ""
}

main "$@"