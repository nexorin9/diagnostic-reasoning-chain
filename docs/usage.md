# 详细使用说明

## 目录

- [环境准备](#环境准备)
- [安装步骤](#安装步骤)
- [基本用法](#基本用法)
- [输入格式](#输入格式)
- [输出格式](#输出格式)
- [高级功能](#高级功能)
- [配置选项](#配置选项)

---

## 环境准备

### 系统要求

- Python 3.9+
- Node.js 18+
- 内存 4GB 以上

### LLM API 密钥（可选）

系统支持以下 LLM 提供商：

| 提供商 | 模型示例 | 说明 |
|--------|----------|------|
| OpenAI | GPT-4, GPT-3.5 | 需要 OpenAI API 密钥 |
| Anthropic | Claude 3 Sonnet | 需要 Anthropic API 密钥 |
| 通义千问 | qwen-turbo, qwen-plus | 需要阿里云 DashScope 密钥 |
| 智谱 AI | GLM-4, GLM-3 | 需要智谱 AI API 密钥 |
| Mock | 内置模拟 | 无需密钥，仅供测试 |

**注意**：如果不配置任何 API 密钥，系统将自动切换到模拟模式，返回预设的推理链结构，便于测试和演示。

---

## 安装步骤

### 1. 克隆项目

```bash
git clone <repository-url>
cd diagnostic-reasoning-chain
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

或使用项目提供的安装脚本：

```bash
# Linux/Mac
./install.sh

# Windows
install.bat
```

### 3. 安装 Node.js 依赖（可选，用于增强 CLI 体验）

```bash
cd cli
npm install
cd ..
```

### 4. 配置环境变量（可选）

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入您的 API 密钥。

---

## 基本用法

### Python CLI

#### 查看帮助

```bash
python -m src.cli --help
```

#### 单病例分析（从文件）

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001
```

#### 单病例分析（从文本）

```bash
python -m src.cli --text "主诉：发热3天，咳嗽咳痰2天。体温38.5℃，双肺呼吸音粗，右下肺可闻及湿啰音。" --guideline GL-001
```

#### 批量处理

```bash
python -m src.cli --batch data/sample_cases/ --guideline GL-001
```

#### 指定输出文件

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --output report.md
```

#### 指定输出格式

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --format json
```

### Node.js CLI

Node.js CLI 提供更友好的交互体验。

#### 查看帮助

```bash
node cli/src/index.js --help
```

#### 分析病历文件

```bash
node cli/src/index.js analyze --input data/sample_cases/sample_case_1.json --guideline GL-001
```

#### 交互式输入

```bash
node cli/src/index.js interactive
```

#### 查看可用指南

```bash
node cli/src/index.js list-guidelines
```

---

## 输入格式

### 病历文件格式（JSON）

```json
{
  "patient_id": "P001",
  "chief_complaint": "主诉：发热3天，咳嗽咳痰2天",
  "history": "现病史：患者3天前受凉后出现发热，体温最高38.5℃，伴咳嗽咳痰，痰液呈黄色黏稠状...",
  "physical_exam": "体格检查：T 38.5℃，P 90次/分，R 20次/分，BP 120/80mmHg...",
  "lab_results": "辅助检查：血常规WBC 12.5×10^9/L，N 85%；胸片示右下肺纹理增粗...",
  "diagnosis": "诊断：社区获得性肺炎"
}
```

### 支持的字段

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| patient_id | string | 是 | 患者唯一标识 |
| chief_complaint | string | 是 | 主诉 |
| history | string | 是 | 现病史 |
| physical_exam | string | 否 | 体格检查 |
| lab_results | string | 否 | 辅助检查/实验室检查 |
| diagnosis | string | 否 | 初步诊断 |

---

## 输出格式

### Markdown 格式（默认）

```markdown
# 诊断推理链分析报告

## 基本信息
- 患者ID: P001
- 分析时间: 2026-03-27 10:30:00
- 偏离评分: 35.5/100

## 推理链概览
🩺 症状 → 🔬 检查 → ⚖️ 鉴别 → 📋 诊断

## 偏离详情

### ⚠️ 跳步推理
1. **[中度]** 缺少鉴别诊断步骤
   - 位置: 推理链节点 #3
   - 描述: 未对"急性支气管炎"进行排除性鉴别

### 🔍 证据缺失
1. **[重度]** 缺少必要检查
   - 位置: 推理链节点 #2
   - 描述: 未进行痰培养检查

## 学习建议
1. 建议补充呼吸道病原学检查
2. 建议增加"急性支气管炎"的鉴别诊断
```

### JSON 格式

```json
{
  "report_id": "RPT-20260327-001",
  "patient_id": "P001",
  "analysis_timestamp": "2026-03-27T10:30:00",
  "deviation_score": 35.5,
  "reasoning_chain": {
    "chain_id": "RC-001",
    "nodes": [...]
  },
  "deviations": [
    {
      "deviation_id": "D-001",
      "deviation_type": "SKIP_STEP",
      "severity": "中度",
      "description": "缺少鉴别诊断步骤"
    }
  ]
}
```

### Text 格式

```
=======================================
诊断推理链分析报告
=======================================

患者ID: P001
分析时间: 2026-03-27 10:30:00
偏离评分: 35.5/100

【偏离概览】
- 跳步推理: 2处
- 证据缺失: 3处
- 逻辑错误: 0处

【严重程度分布】
- 🟢 轻度: 2处
- 🟡 中度: 2处
- 🟠 重度: 1处
- 🔴 危重: 0处
```

---

## 高级功能

### 跳过 LLM 推理链提取

如果只想使用规则引擎进行分析（不调用 LLM），可以使用 `--skip-llm` 参数：

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --skip-llm
```

### 指定 LLM 提供商和模型

```bash
# 使用 Claude 3
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --provider anthropic --model claude-3-sonnet-20240229

# 使用 GPT-4
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --provider openai --model gpt-4

# 使用通义千问
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --provider dashscope --model qwen-plus
```

### 详细输出模式

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --verbose
```

### 静默模式（仅显示关键信息）

```bash
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --quiet
```

### 批量处理并生成科室报告

```bash
python -m src.cli --batch data/sample_cases/ --guideline GL-001 --output department_report.md
```

批量处理会生成科室级汇总报告，包含：
- 总体统计（病历数、偏离数、合格率）
- 常见偏离模式排行
- 医生推理质量排行
- 改进建议

---

## 配置选项

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| OPENAI_API_KEY | OpenAI API 密钥 | - |
| OPENAI_MODEL | OpenAI 模型 | gpt-4 |
| ANTHROPIC_API_KEY | Anthropic API 密钥 | - |
| ANTHROPIC_MODEL | Anthropic 模型 | claude-3-sonnet-20240229 |
| DASHSCOPE_API_KEY | 阿里云 DashScope 密钥 | - |
| DASHSCOPE_MODEL | 通义千问模型 | qwen-plus |
| ZHIPU_API_KEY | 智谱 AI API 密钥 | - |
| ZHIPU_MODEL | 智谱 AI 模型 | glm-4 |
| LOG_LEVEL | 日志级别 | INFO |

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| -i, --input | 输入病历文件路径（JSON格式） | - |
| -t, --text | 直接输入病历文本 | - |
| -b, --batch | 批量处理目录 | - |
| -g, --guideline | 指南ID或指南文件路径 | - |
| --guideline-dir | 指南文件目录 | data |
| -o, --output | 输出报告文件路径 | stdout |
| -f, --format | 输出格式：text/markdown/json | markdown |
| -m, --model | 指定LLM模型 | - |
| -p, --provider | 指定LLM提供商 | auto |
| --skip-llm | 跳过LLM推理链提取 | false |
| -v, --verbose | 显示详细输出 | false |
| -q, --quiet | 仅显示关键信息 | false |

---

## 故障排除

### 问题：Import Error 或 Module Not Found

```bash
pip install -r requirements.txt
```

### 问题：API 调用失败

1. 检查 `.env` 文件中的 API 密钥是否正确
2. 检查网络连接是否正常
3. 确认 API 密钥额度是否充足

### 问题：批量处理无输出

1. 检查批量处理目录路径是否正确
2. 确认目录中包含有效的 JSON 病历文件

### 问题：Node.js CLI 报错

```bash
cd cli
npm install
npx tsc
```
