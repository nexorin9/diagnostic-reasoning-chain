#!/bin/bash
# 诊断推理链逆向重建与偏离检测系统 - 快速启动脚本

set -e

echo "================================================"
echo "  诊断推理链逆向重建与偏离检测系统 - 快速启动"
echo "================================================"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 检查 Python 版本
check_python() {
    echo -e "${BLUE}[1/5] 检查 Python 环境...${NC}"
    if command -v python3 &> /dev/null; then
        PYTHON_CMD=python3
    elif command -v python &> /dev/null; then
        PYTHON_CMD=python
    else
        echo -e "${RED}错误: 未找到 Python，请先安装 Python 3.9+${NC}"
        exit 1
    fi

    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}  ✓ Python $PYTHON_VERSION${NC}"
}

# 检查 pip
check_pip() {
    echo -e "${BLUE}[2/5] 检查 pip...${NC}"
    if ! $PYTHON_CMD -m pip --version &> /dev/null; then
        echo -e "${RED}错误: 未找到 pip，请先安装 pip${NC}"
        exit 1
    fi
    echo -e "${GREEN}  ✓ pip 可用${NC}"
}

# 安装依赖
install_deps() {
    echo -e "${BLUE}[3/5] 安装 Python 依赖...${NC}"
    $PYTHON_CMD -m pip install -r requirements.txt --quiet
    echo -e "${GREEN}  ✓ Python 依赖安装完成${NC}"
}

# 安装 Node.js CLI 依赖（可选）
install_node_deps() {
    echo -e "${BLUE}[4/5] 安装 Node.js CLI 依赖（可选）...${NC}"
    if command -v node &> /dev/null && command -v npm &> /dev/null; then
        cd cli && npm install --silent && cd ..
        echo -e "${GREEN}  ✓ Node.js CLI 依赖安装完成${NC}"
    else
        echo -e "${YELLOW}  ⚠ Node.js 未安装，跳过 CLI 增强功能${NC}"
    fi
}

# 运行示例
run_example() {
    echo -e "${BLUE}[5/5] 运行示例分析...${NC}"
    echo ""

    # 检查是否有示例病历
    if [ -f "data/sample_cases/sample_case_1.json" ]; then
        echo -e "${GREEN}================================================${NC}"
        echo -e "${GREEN}  运行示例分析（社区获得性肺炎）${NC}"
        echo -e "${GREEN}================================================${NC}"
        echo ""

        $PYTHON_CMD -m src.cli \
            --input data/sample_cases/sample_case_1.json \
            --guideline GL-001 \
            --format markdown
    else
        echo -e "${YELLOW}  ⚠ 未找到示例病历文件，跳过示例运行${NC}"
    fi
}

# 显示帮助信息
show_help() {
    echo ""
    echo "================================================"
    echo "  快速开始使用${NC}"
    echo "================================================"
    echo ""
    echo "  基本用法:"
    echo ""
    echo "    # 分析病历文件"
    echo "    python -m src.cli --input <病历文件> --guideline <指南ID>"
    echo ""
    echo "    # 从文本分析"
    echo "    python -m src.cli --text \"主诉：...\" --guideline GL-001"
    echo ""
    echo "    # 批量处理"
    echo "    python -m src.cli --batch <目录> --guideline GL-001"
    echo ""
    echo "    # 查看帮助"
    echo "    python -m src.cli --help"
    echo ""
    echo "  详细文档请参考:"
    echo "    docs/usage.md  - 详细使用说明"
    echo "    docs/examples.md - 使用示例"
    echo ""
}

# 主流程
main() {
    check_python
    check_pip
    install_deps
    install_node_deps
    run_example
    show_help

    echo ""
    echo -e "${GREEN}================================================${NC}"
    echo -e "${GREEN}  设置完成！${NC}"
    echo -e "${GREEN}================================================${NC}"
    echo ""
}

# 解析参数
case "${1:-}" in
    --help|-h)
        show_help
        exit 0
        ;;
    --skip-examples)
        check_python
        check_pip
        install_deps
        install_node_deps
        show_help
        ;;
    *)
        main
        ;;
esac
