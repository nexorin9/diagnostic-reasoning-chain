# 诊断推理链逆向重建与偏离检测系统

## 项目简介

从电子病历中自动提取诊断决策链（主诉→检查→鉴别→诊断），与标准临床指南对比，标记跳步推理或证据缺失，帮助低年资医生学习规范诊断思维。

## 核心功能

1. **病历文本解析与要素提取** - 从非结构化病历文本中自动提取临床要素
2. **LLM推理链重建** - 调用大语言模型从病历记录中提取完整诊断推理链
3. **指南路径对比** - 将病历推理链与标准临床指南进行对比分析
4. **偏离标记与报告生成** - 自动识别并标记跳步推理、证据缺失等偏离情况
5. **CLI交互界面** - 提供命令行界面，支持单病例分析和批量处理

## 技术栈

- **Python** - 数据处理、LLM调用、指南对比、报告生成
- **TypeScript/Node.js** - CLI界面封装
- **LLM API** - 支持 OpenAI GPT / Claude 等主流大语言模型

## 项目结构

```
diagnostic-reasoning-chain/
├── src/                    # Python核心代码
│   ├── models.py           # 数据模型定义
│   ├── parser.py           # 病历文本解析器
│   ├── llm_extractor.py    # LLM推理链提取
│   ├── guideline.py        # 临床指南加载
│   ├── comparator.py       # 推理链对比器
│   ├── report_generator.py # 报告生成器
│   ├── visualizer.py       # 可视化模块
│   ├── cli.py              # Python CLI入口
│   └── ...
├── cli/                    # TypeScript CLI
│   └── src/
├── data/                   # 示例数据和指南
├── docs/                   # 文档
├── requirements.txt       # Python依赖
└── package.json           # Node.js依赖
```

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+（可选，用于增强CLI体验）
- LLM API密钥（可选，不配置则使用模拟模式）

### 一键启动（推荐）

```bash
# Linux/Mac
./quickstart.sh

# Windows
quickstart.bat
```

### 手动安装

```bash
# Python依赖
pip install -r requirements.txt

# Node.js依赖（可选）
cd cli && npm install && cd ..
```

### 配置

复制 `.env.example` 为 `.env`（可选，不配置则使用模拟模式）：

```bash
cp .env.example .env
```

编辑 `.env`，填入您的API密钥：

```bash
# OpenAI (GPT-4/GPT-3.5)
OPENAI_API_KEY=sk-your-openai-key-here

# 或 Anthropic (Claude 3)
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here

# 或 阿里云通义千问
DASHSCOPE_API_KEY=your-dashscope-key-here

# 或 智谱AI GLM-4
ZHIPU_API_KEY=your-zhipu-key-here
```

**无API密钥运行**：如果不配置任何API密钥，系统将自动切换到**模拟模式**，返回预设的推理链结构，便于测试和演示。

### 使用

#### Python CLI

```bash
# 单病例分析（从文件）
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001

# 单病例分析（从文本）
python -m src.cli --text "主诉：发热3天..." --guideline GL-001

# 指定输出文件
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --output report.md

# 指定输出格式（text/markdown/json）
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --format json

# 批量处理（生成科室级报告）
python -m src.cli --batch data/sample_cases/ --guideline GL-001

# 跳过LLM，仅用规则分析
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --skip-llm

# 查看完整帮助
python -m src.cli --help
```

#### Node.js CLI（增强交互体验）

```bash
# 分析病历文件
node cli/src/index.js analyze --input data/sample_cases/sample_case_1.json --guideline GL-001

# 交互式问答模式
node cli/src/index.js interactive

# 列出可用指南
node cli/src/index.js list-guidelines
```

## 详细文档

- [docs/usage.md](docs/usage.md) - 完整使用说明、配置选项、输入输出格式详解
- [docs/examples.md](docs/examples.md) - 11个实际使用示例

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户界面层 (CLI)                          │
│  ┌──────────────────────┐    ┌────────────────────────────────┐ │
│  │   Python CLI (src/)  │    │  TypeScript CLI (cli/src/)     │ │
│  │   - argparse         │    │  - commander.js                │ │
│  │   - 核心分析引擎     │    │  - 交互式问答                  │ │
│  │   - 批量处理         │    │  - 彩色输出                    │ │
│  └──────────────────────┘    └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                       核心分析引擎层                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ parser.py   │  │llm_extractor│  │    comparator.py        │  │
│  │ 病历解析器  │  │  LLM提取器  │  │   推理链对比器          │  │
│  │             │  │             │  │  - 跳步检测             │  │
│  │ - 症状提取  │  │ - 推理链重建 │  │  - 证据缺口检测         │  │
│  │ - 诊断提取  │  │ - 结构化解析 │  │  - 逻辑错误检测         │  │
│  │ - 检验结果  │  │ - Mock模式   │  │  - 偏离评分计算         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────────────────┐   │
│  │ report_generator.py │  │    visualizer.py                │   │
│  │    报告生成器        │  │       可视化模块                │   │
│  │ - 文本报告          │  │  - 推理链流程图                 │   │
│  │ - Markdown报告      │  │  - 偏离标注可视化               │   │
│  │ - JSON结构化报告    │  │  - 指南对比图                   │   │
│  │ - LLM叙述分析       │  │                                 │   │
│  └─────────────────────┘  └─────────────────────────────────┘   │
│                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────────────────┐   │
│  │ guideline.py        │  │    department_analyzer.py      │   │
│  │   临床指南加载      │  │       科室分析器                │   │
│  │ - JSON/YAML加载    │  │  - 科室质量统计                 │   │
│  │ - 指南搜索         │  │  - 常见偏离发现                 │   │
│  │ - 指南合并         │  │  - 医生质量排行                 │   │
│  └─────────────────────┘  └─────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                        数据模型层 (models.py)                    │
│  ClinicalRecord │ ReasoningChain │ GuidelinePath │ Deviation    │
│  ReasoningNode  │ GuidelineStep  │ AnalysisReport              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      外部数据与API                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │ 示例病历数据 │  │ 临床指南数据 │  │ LLM API              │   │
│  │ data/        │  │ data/        │  │ OpenAI/Claude/       │   │
│  │ sample_cases │  │ guidelines   │  │ 通义千问/智谱AI      │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 核心模块说明

| 模块 | 功能 | 依赖 |
|------|------|------|
| `parser.py` | 病历文本解析，提取症状、诊断、检验结果等 | models.py |
| `llm_extractor.py` | 调用LLM提取推理链，支持多provider | models.py, prompts.py, config.py |
| `guideline.py` | 加载和管理临床指南 | models.py |
| `comparator.py` | 对比推理链与指南，检测偏离 | models.py, guideline.py |
| `report_generator.py` | 生成多种格式的分析报告 | models.py, comparator.py, visualizer.py |
| `visualizer.py` | 生成推理链可视化图 | models.py |
| `batch_processor.py` | 批量处理和科室报告 | models.py, report_generator.py |
| `department_analyzer.py` | 科室质量统计分析 | models.py |

## 使用场景

- 教学医院低年资医生规范化诊断思维训练
- 病历质控与诊断合理性审核
- 科室诊断推理质量统计分析
- 临床指南依从性评估

## 文字版截图

### 单病例分析输出示例

```
$ python -m src.cli --input data/sample_cases/sample_case_2.json --guideline GL-002 --verbose

[INFO] 诊断推理链分析开始
[INFO] 加载病历数据: sample_case_2.json
[INFO] 找到相关指南: 急性冠脉综合征 (GL-002)
[INFO] 开始LLM推理链提取...
[INFO] LLM推理链提取完成，节点数: 4
[INFO] 开始偏离检测...
[INFO] 发现偏离: 14 处
[INFO] 生成分析报告...

═══════════════════════════════════════════════════════════════
              诊断推理链偏离检测报告
═══════════════════════════════════════════════════════════════

患者ID: PAT-002
指南: 急性冠脉综合征 (GL-002)
偏离评分: 35.5 / 100

───────────────────────────────────────────────────────────────
🩺 推理链概览
──────────────────────────────────────────────────────────────
  [症状] 主诉：胸痛2小时
    ↓
  [诊断] 急性心肌梗死

⚠️  检测到 14 处偏离
───────────────────────────────────────────────────────────────

🔴 【危重】跳步推理 (HIGH)
   位置: 诊断节点
   说明: 缺少心电图检查直接诊断心肌梗死

🔴 【危重】证据缺失 (HIGH)
   位置: 检查节点
   说明: 缺少心肌酶谱检查

🟡 【中度】跳步推理 (MEDIUM)
   位置: 鉴别节点
   说明: 未进行完整的鉴别诊断

... (更多偏离详情见完整报告)

───────────────────────────────────────────────────────────────
📚 学习建议
──────────────────────────────────────────────────────────────
  1. 建议补充心电图检查（ECG）以确认诊断
  2. 建议完善心肌酶谱检查
  3. 建议增加主动脉夹层鉴别诊断

═══════════════════════════════════════════════════════════════
```

### 批量科室分析输出示例

```
$ python -m src.cli --batch data/sample_cases/ --guideline GL-001

═══════════════════════════════════════════════════════════════
            科室诊断推理质量报告
═══════════════════════════════════════════════════════════════

统计概览:
  总病历数: 3
  总偏离数: 36
  平均偏离评分: 42.3 / 100
  合格率: 33.3%

问题高发疾病:
  1. 急性冠脉综合征 (14处偏离)
  2. 社区获得性肺炎 (13处偏离)
  3. 急性胃炎 (9处偏离)

常见偏离类型:
  1. 证据缺失 (EVIDENCE_GAP): 22次
  2. 跳步推理 (SKIP_STEP): 11次
  3. 逻辑错误 (LOGICAL_ERROR): 3次

科室质量等级: C (60-75分)

改进建议:
  1. 加强实验室检查的规范性
  2. 完善鉴别诊断流程
  3. 建议参考临床指南补充必要检查
```

## FAQ

### Q: 如何获取LLM API密钥？

**A:**
- **OpenAI**: 访问 [OpenAI Platform](https://platform.openai.com/) 注册并获取API Key
- **Anthropic Claude**: 访问 [Anthropic Console](https://console.anthropic.com/) 注册并获取API Key
- **阿里云通义千问**: 访问 [阿里云百炼](https://bailian.console.aliyun.com/) 申请
- **智谱AI**: 访问 [智谱AI开放平台](https://open.bigmodel.cn/) 申请

配置方式：将密钥写入 `.env` 文件，详见上方「配置」章节。

### Q: 没有API密钥可以正常使用吗？

**A:** 可以。系统内置了**Mock模式**，在未配置API密钥时会自动启用。Mock模式返回预设的推理链结构，便于测试和演示功能。但Mock模式的分析结果为模拟数据，不能用于真实临床场景。

### Q: 支持哪些输入病历格式？

**A:** 系统支持以下输入格式：
- **JSON格式病历文件**：包含 `patient_id`、`chief_complaint`、`history`、`physical_exam`、`lab_results`、`diagnosis` 等字段
- **纯文本病历**：通过 `--text` 参数直接输入自然语言病历文本，系统会自动解析

详见 [docs/usage.md](docs/usage.md) 中的「输入格式说明」章节。

### Q: 如何添加自定义临床指南？

**A:** 将指南以JSON格式添加到 `data/sample_guidelines.json` 文件中，或创建新的JSON文件放在 `data/` 目录下。指南格式示例：

```json
{
  "guideline_id": "GL-006",
  "disease_name": "疾病名称",
  "standard_steps": [
    {
      "step_order": 1,
      "step_type": "症状",
      "description": "步骤描述",
      "required_evidence": ["必要证据"]
    }
  ],
  "required_evidence": ["总体必要证据"]
}
```

### Q: 批量处理的支持多少病历？

**A:** 批量处理无严格限制，主要取决于：
- 系统的内存大小
- 指南文件的大小
- 单个病历的分析复杂度

建议单次批量处理不超过1000份病历。

### Q: 如何解读偏离评分？

**A:** 偏离评分（0-100分）越低表示推理越规范：
- **0-25分**：优秀 - 几乎无偏离
- **26-50分**：良好 - 存在少量偏离
- **51-75分**：一般 - 存在中等偏离，需要改进
- **76-100分**：较差 - 存在严重偏离，建议重新审视诊断流程

### Q: 系统的分析结果可以用于临床决策吗？

**A:** **不能**。本系统仅作为**教学辅助工具**和**研究用途**，不能用于实际的临床诊断决策。系统的分析结果仅供参考，低年资医生应在上级医师指导下使用，最终诊断决策必须由具有执业资格的医师做出。

### Q: 病历数据是否会被上传或保存？

**A:** 不会。所有病历数据均在本地处理，不会被上传到任何外部服务器。如果您配置了LLM API，病历数据会发送到相应的API服务商进行处理，请参考各API服务商的数据隐私政策。

### Q: TypeScript CLI和Python CLI有什么区别？

**A:**
| 特性 | Python CLI | TypeScript CLI |
|------|------------|----------------|
| 安装依赖 | pip (Python) | npm (Node.js) |
| 交互模式 | 仅文本 | 交互式问答 |
| 输出样式 | 基础彩色 | 丰富彩色 + 动画 |
| 功能覆盖 | 全部功能 | 核心功能 |
| 跨平台 | Windows/Linux/Mac | Windows/Linux/Mac |

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
