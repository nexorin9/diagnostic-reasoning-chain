# 使用示例

本文档提供丰富的实际使用示例，帮助用户快速上手。

---

## 示例 1：基础单病例分析

### 场景

分析一份社区获得性肺炎（CAP）病历，评估诊断推理链是否符合标准指南。

### 病历文件（sample_case_1.json）

```bash
# 分析病历，使用指南ID指定
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001

# 输出到文件
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --output report.md

# 使用指定格式
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --format json
```

### 预期输出

报告将显示：
- 推理链流程图（症状→检查→鉴别→诊断）
- 偏离详情列表（跳步推理、证据缺失）
- 偏离严重度评分
- 学习建议

---

## 示例 2：从文本直接分析

### 场景

快速分析一段病历文本，无需创建文件。

### 命令

```bash
python -m src.cli \
  --text "主诉：发热3天，咳嗽咳痰2天。体温38.5℃，双肺呼吸音粗，右下肺可闻及湿啰音。血常规：WBC 12.5×10^9/L，N 85%。胸片示右下肺纹理增粗。" \
  --guideline GL-001 \
  --format markdown
```

### 适用场景

- 快速测试
- 紧急分析
- 教学演示

---

## 示例 3：批量科室质量分析

### 场景

科室主任希望了解本月病历的诊断推理质量，生成科室级报告。

### 命令

```bash
python -m src.cli --batch data/sample_cases/ --guideline GL-001 --output department_report.md
```

### 批量报告内容

```markdown
# 科室诊断推理质量报告

## 统计概览
- 分析病历数: 3
- 总偏离数: 36
- 平均偏离评分: 43.2/100
- 合格率: 50%

## 常见偏离排行
1. 🔍 证据缺失 - 缺少必要检查（占比 65%）
2. ⚠️ 跳步推理 - 缺少鉴别诊断（占比 30%）
3. ❌ 逻辑错误 - 证据与结论矛盾（占比 5%）

## 严重程度分布
- 🟢 轻度: 15处 (42%)
- 🟡 中度: 12处 (33%)
- 🟠 重度: 8处 (22%)
- 🔴 危重: 1处 (3%)

## 改进建议
1. 加强呼吸道病原学检查意识
2. 规范鉴别诊断流程
3. 重视实验室检查结果的解读
```

---

## 示例 4：使用 Claude 3 分析

### 场景

使用 Claude 3 作为 LLM 提供商进行推理链提取。

### 命令

```bash
python -m src.cli \
  --input data/sample_cases/sample_case_1.json \
  --guideline GL-001 \
  --provider anthropic \
  --model claude-3-sonnet-20240229
```

### 配置 .env

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
ANTHROPIC_MODEL=claude-3-sonnet-20240229
```

---

## 示例 5：交互式问答模式

### 场景

用户没有现成的病历文件，希望通过交互式问答输入病历信息。

### 命令

```bash
node cli/src/index.js interactive
```

### 交互流程

```
? 请选择操作 (Use arrow keys)
❯ 分析病历文件
  启动交互式问答模式，引导输入病历
  列出可用的临床指南

? 请输入患者ID: P001
? 请输入主诉: 发热3天，咳嗽咳痰2天
? 请输入现病史: 患者3天前受凉后出现发热...
? 请输入体格检查 (可选):
? 请输入辅助检查 (可选):
? 请输入诊断 (可选):
? 请选择指南 (Use arrow keys)
❯ 社区获得性肺炎 (GL-001)
  急性冠脉综合征 (GL-002)
  急性胃炎 (GL-003)
  2型糖尿病 (GL-004)
  原发性高血压 (GL-005)

正在分析病历...
✅ 分析完成！
```

---

## 示例 6：列出可用指南

### 命令

```bash
# Python CLI
python -m src.cli --guideline-dir data

# Node.js CLI
node cli/src/index.js list-guidelines
```

### 输出

```
可用的临床指南：

┌─────────────────┬────────────────────────────────┬─────────┐
│ 指南ID          │ 疾病名称                        │ 步骤数  │
├─────────────────┼────────────────────────────────┼─────────┤
│ GL-001          │ 社区获得性肺炎                  │ 6       │
│ GL-002          │ 急性冠脉综合征                  │ 7       │
│ GL-003          │ 急性胃炎                        │ 5       │
│ GL-004          │ 2型糖尿病                       │ 6       │
│ GL-005          │ 原发性高血压                    │ 5       │
└─────────────────┴────────────────────────────────┴─────────┘
```

---

## 示例 7：跳过 LLM，仅用规则分析

### 场景

在没有 API 密钥或只想快速验证规则引擎时使用。

### 命令

```bash
python -m src.cli \
  --input data/sample_cases/sample_case_1.json \
  --guideline GL-001 \
  --skip-llm
```

### 说明

`--skip-llm` 参数会跳过 LLM 推理链提取步骤，仅使用内置规则引擎进行：
- 病历文本解析
- 指南步骤匹配
- 偏离检测

---

## 示例 8：详细输出模式

### 命令

```bash
python -m src.cli \
  --input data/sample_cases/sample_case_1.json \
  --guideline GL-001 \
  --verbose
```

### 输出差异

详细模式会显示：
- 病历解析过程
- LLM 调用详情（如使用）
- 每个节点的匹配结果
- 偏离检测的详细推理

---

## 示例 9：JSON 输出用于程序处理

### 场景

将分析结果集成到其他系统或进行后处理。

### 命令

```bash
python -m src.cli \
  --input data/sample_cases/sample_case_1.json \
  --guideline GL-001 \
  --format json \
  --output result.json
```

### JSON 输出结构

```json
{
  "report_id": "RPT-20260327-001",
  "patient_id": "P001",
  "analysis_timestamp": "2026-03-27T10:30:00",
  "deviation_score": 35.5,
  "reasoning_chain": {
    "chain_id": "RC-001",
    "patient_id": "P001",
    "nodes": [
      {
        "node_id": "N001",
        "node_type": "症状",
        "description": "发热3天，咳嗽咳痰2天",
        "evidence": "主诉"
      }
    ],
    "edges": [
      {"from": "N001", "to": "N002", "relation": "导致"}
    ],
    "entry_point": "N001",
    "conclusion": "社区获得性肺炎"
  },
  "deviations": [
    {
      "deviation_id": "D001",
      "deviation_type": "EVIDENCE_GAP",
      "location": "N002",
      "description": "缺少必要检查：痰培养",
      "severity": "中度",
      "suggestion": "建议完善病原学检查"
    }
  ]
}
```

---

## 示例 10：静默模式

### 场景

程序化调用，只需结果不需日志输出。

### 命令

```bash
python -m src.cli \
  --input data/sample_cases/sample_case_1.json \
  --guideline GL-001 \
  --quiet \
  --output result.json
```

---

## 示例 11：完整工作流示例

### 场景

教学医院带教老师希望分析一批实习医生的病历书写质量。

```bash
#!/bin/bash

# 1. 创建输出目录
mkdir -p output/reports

# 2. 批量分析所有病历
python -m src.cli \
  --batch data/sample_cases/ \
  --guideline GL-001 \
  --format markdown

# 3. 生成科室汇总报告
python -m src.cli \
  --batch data/sample_cases/ \
  --guideline GL-001 \
  --output output/department_report.md

# 4. 导出JSON格式用于后续分析
python -m src.cli \
  --batch data/sample_cases/ \
  --guideline GL-001 \
  --format json \
  --output output/reports/
```

---

## 示例 12：Windows 批处理示例

```batch
@echo off
REM 诊断推理链分析 - Windows 批处理示例

REM 激活虚拟环境（如果有）
REM call venv\Scripts\activate.bat

REM 设置 Python 模块路径
set PYTHONPATH=%CD%

REM 分析单个病历
python -m src.cli --input data\sample_cases\sample_case_1.json --guideline GL-001 --output report.md

echo 分析完成！报告已保存到 report.md
pause
```
