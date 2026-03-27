# Diagnostic Reasoning Chain Reverse Reconstruction and Deviation Detection System

## Project Overview

Automatically extract diagnostic decision chains (chief complaint → examination → differential → diagnosis) from electronic medical records (EMRs), compare them against standard clinical guidelines, and flag skipped reasoning steps or missing evidence to help junior physicians learn standardized diagnostic thinking.

## Core Features

1. **Medical Record Text Parsing and Element Extraction** - Automatically extract clinical elements from unstructured medical record text
2. **LLM Reasoning Chain Reconstruction** - Invoke large language models to extract complete diagnostic reasoning chains from medical records
3. **Guideline Path Comparison** - Compare medical record reasoning chains with standard clinical guidelines
4. **Deviation Marking and Report Generation** - Automatically identify and mark deviations such as skipped reasoning steps and missing evidence
5. **CLI Interactive Interface** - Command-line interface supporting single case analysis and batch processing

## Tech Stack

- **Python** - Data processing, LLM invocation, guideline comparison, report generation
- **TypeScript/Node.js** - CLI interface wrapper
- **LLM API** - Supports OpenAI GPT / Claude and other major large language models

## Project Structure

```
diagnostic-reasoning-chain/
├── src/                    # Python core code
│   ├── models.py           # Data model definitions
│   ├── parser.py           # Medical record text parser
│   ├── llm_extractor.py    # LLM reasoning chain extraction
│   ├── guideline.py        # Clinical guideline loader
│   ├── comparator.py       # Reasoning chain comparator
│   ├── report_generator.py # Report generator
│   ├── visualizer.py       # Visualization module
│   ├── cli.py              # Python CLI entry point
│   └── ...
├── cli/                    # TypeScript CLI
│   └── src/
├── data/                   # Sample data and guidelines
├── docs/                   # Documentation
├── requirements.txt       # Python dependencies
└── package.json           # Node.js dependencies
```

## Quick Start

### Environment Requirements

- Python 3.9+
- Node.js 18+ (optional, for enhanced CLI experience)
- LLM API key (optional; if not configured, mock mode is used)

### One-Click Startup (Recommended)

```bash
# Linux/Mac
./quickstart.sh

# Windows
quickstart.bat
```

### Manual Installation

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies (optional)
cd cli && npm install && cd ..
```

### Configuration

Copy `.env.example` to `.env` (optional; if not configured, mock mode is used):

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

```bash
# OpenAI (GPT-4/GPT-3.5)
OPENAI_API_KEY=sk-your-openai-key-here

# Or Anthropic (Claude 3)
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here

# Or Alibaba Cloud Tongyi Qianwen
DASHSCOPE_API_KEY=your-dashscope-key-here

# Or Zhipu AI GLM-4
ZHIPU_API_KEY=your-zhipu-key-here
```

**Running without API keys**: If no API keys are configured, the system automatically switches to **mock mode**, returning a preset reasoning chain structure for testing and demonstration.

### Usage

#### Python CLI

```bash
# Single case analysis (from file)
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001

# Single case analysis (from text)
python -m src.cli --text "主诉：发热3天..." --guideline GL-001

# Specify output file
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --output report.md

# Specify output format (text/markdown/json)
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --format json

# Batch processing (generate department-level report)
python -m src.cli --batch data/sample_cases/ --guideline GL-001

# Skip LLM, rule-based analysis only
python -m src.cli --input data/sample_cases/sample_case_1.json --guideline GL-001 --skip-llm

# View full help
python -m src.cli --help
```

#### Node.js CLI (Enhanced Interactive Experience)

```bash
# Analyze medical record file
node cli/src/index.js analyze --input data/sample_cases/sample_case_1.json --guideline GL-001

# Interactive Q&A mode
node cli/src/index.js interactive

# List available guidelines
node cli/src/index.js list-guidelines
```

## Detailed Documentation

- [docs/usage.md](docs/usage.md) - Complete usage instructions, configuration options, input/output format details
- [docs/examples.md](docs/examples.md) - 11 practical usage examples

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface Layer (CLI)                │
│  ┌──────────────────────┐    ┌────────────────────────────────┐ │
│  │   Python CLI (src/)  │    │  TypeScript CLI (cli/src/)     │ │
│  │   - argparse         │    │  - commander.js                │ │
│  │   - Core analysis    │    │  - Interactive Q&A             │ │
│  │   - Batch processing  │    │  - Color output               │ │
│  └──────────────────────┘    └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                       Core Analysis Engine Layer                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ parser.py   │  │llm_extractor│  │    comparator.py        │  │
│  │ Record parser│ │ LLM extractor│ │   Reasoning comparator │  │
│  │             │  │             │  │  - Skip detection       │  │
│  │ - Symptom   │  │ - Chain     │  │  - Evidence gap detection│  │
│  │   extraction│  │   reconstruction│ │  - Logic error detection│ │
│  │ - Diagnosis │  │ - Structured│  │  - Deviation scoring    │  │
│  │   extraction│  │   parsing   │  │                         │  │
│  │ - Lab results│ │ - Mock mode │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────────────────┐   │
│  │ report_generator.py │  │    visualizer.py                │   │
│  │    Report generator │  │       Visualizer                │   │
│  │ - Text report      │  │  - Reasoning chain flowchart    │   │
│  │ - Markdown report  │  │  - Deviation annotation viz      │   │
│  │ - JSON structured  │  │  - Guideline comparison chart   │   │
│  │   report           │  │                                 │   │
│  │ - LLM narrative    │  │                                 │   │
│  └─────────────────────┘  └─────────────────────────────────┘   │
│                                                                  │
│  ┌─────────────────────┐  ┌─────────────────────────────────┐   │
│  │ guideline.py        │  │    department_analyzer.py      │   │
│  │   Guideline loader  │  │       Department analyzer      │   │
│  │ - JSON/YAML load   │  │  - Dept quality statistics      │   │
│  │ - Guideline search  │  │  - Common deviation discovery  │   │
│  │ - Guideline merge   │  │  - Doctor quality ranking      │   │
│  └─────────────────────┘  └─────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                        Data Model Layer (models.py)               │
│  ClinicalRecord │ ReasoningChain │ GuidelinePath │ Deviation   │
│  ReasoningNode  │ GuidelineStep  │ AnalysisReport               │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      External Data & APIs                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │ Sample record│  │ Clinical     │  │ LLM API              │   │
│  │ data         │  │ guidelines   │  │ OpenAI/Claude/      │   │
│  │ data/        │  │ data/        │  │ Tongyi/Zhipu        │   │
│  │ sample_cases │  │ guidelines   │  │                      │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Core Module Description

| Module | Function | Dependencies |
|--------|----------|--------------|
| `parser.py` | Parse medical record text, extract symptoms, diagnoses, lab results | models.py |
| `llm_extractor.py` | Invoke LLM to extract reasoning chains, multi-provider support | models.py, prompts.py, config.py |
| `guideline.py` | Load and manage clinical guidelines | models.py |
| `comparator.py` | Compare reasoning chains with guidelines, detect deviations | models.py, guideline.py |
| `report_generator.py` | Generate analysis reports in multiple formats | models.py, comparator.py, visualizer.py |
| `visualizer.py` | Generate reasoning chain visualization | models.py |
| `batch_processor.py` | Batch processing and department reports | models.py, report_generator.py |
| `department_analyzer.py` | Department quality statistical analysis | models.py |

## Use Cases

- Standardized diagnostic thinking training for junior physicians in teaching hospitals
- Medical record quality control and diagnostic rationality review
- Department-level diagnostic reasoning quality statistical analysis
- Clinical guideline compliance evaluation

## Text Screenshot

### Single Case Analysis Output Example

```
$ python -m src.cli --input data/sample_cases/sample_case_2.json --guideline GL-002 --verbose

[INFO] Diagnostic reasoning chain analysis started
[INFO] Loading medical record data: sample_case_2.json
[INFO] Found relevant guideline: Acute Coronary Syndrome (GL-002)
[INFO] Starting LLM reasoning chain extraction...
[INFO] LLM reasoning chain extraction complete, node count: 4
[INFO] Starting deviation detection...
[INFO] Deviations found: 14
[INFO] Generating analysis report...

═══════════════════════════════════════════════════════════════
              Diagnostic Reasoning Chain Deviation Report
═══════════════════════════════════════════════════════════════

Patient ID: PAT-002
Guideline: Acute Coronary Syndrome (GL-002)
Deviation Score: 35.5 / 100

───────────────────────────────────────────────────────────────
🩺 Reasoning Chain Overview
──────────────────────────────────────────────────────────────
  [Symptom] Chief complaint: Chest pain for 2 hours
    ↓
  [Diagnosis] Acute myocardial infarction

⚠️  14 deviations detected
───────────────────────────────────────────────────────────────

🔴 [CRITICAL] Skipped reasoning (HIGH)
   Location: Diagnosis node
   Description: Missing ECG examination for direct diagnosis of myocardial infarction

🔴 [CRITICAL] Missing evidence (HIGH)
   Location: Examination node
   Description: Missing cardiac enzyme panel examination

🟡 [MODERATE] Skipped reasoning (MEDIUM)
   Location: Differential node
   Description: Incomplete differential diagnosis performed

... (More deviation details in full report)

───────────────────────────────────────────────────────────────
📚 Learning Suggestions
──────────────────────────────────────────────────────────────
  1. Recommend adding ECG examination (ECG) to confirm diagnosis
  2. Recommend completing cardiac enzyme panel examination
  3. Recommend adding aortic dissection to differential diagnosis

═══════════════════════════════════════════════════════════════
```

### Batch Department Analysis Output Example

```
$ python -m src.cli --batch data/sample_cases/ --guideline GL-001

═══════════════════════════════════════════════════════════════
            Department Diagnostic Reasoning Quality Report
═══════════════════════════════════════════════════════════════

Statistics Overview:
  Total records: 3
  Total deviations: 36
  Average deviation score: 42.3 / 100
  Pass rate: 33.3%

High-Frequency Disease Issues:
  1. Acute Coronary Syndrome (14 deviations)
  2. Community-Acquired Pneumonia (13 deviations)
  3. Acute Gastritis (9 deviations)

Common Deviation Types:
  1. Missing evidence (EVIDENCE_GAP): 22 times
  2. Skipped reasoning (SKIP_STEP): 11 times
  3. Logic error (LOGICAL_ERROR): 3 times

Department Quality Grade: C (60-75 points)

Improvement Suggestions:
  1. Strengthen standardization of laboratory examinations
  2. Improve differential diagnosis workflow
  3. Recommend supplementing necessary examinations per clinical guidelines
```

## FAQ

### Q: How to obtain an LLM API key?

**A:**
- **OpenAI**: Visit [OpenAI Platform](https://platform.openai.com/) to register and get an API key
- **Anthropic Claude**: Visit [Anthropic Console](https://console.anthropic.com/) to register and get an API key
- **Alibaba Cloud Tongyi Qianwen**: Visit [Alibaba Cloud Bailian](https://bailian.console.aliyun.com/) to apply
- **Zhipu AI**: Visit [Zhipu AI Open Platform](https://open.bigmodel.cn/) to apply

Configuration: Write the key to the `.env` file, see the "Configuration" section above.

### Q: Can the system work properly without an API key?

**A:** Yes. The system has a built-in **mock mode** that automatically activates when no API key is configured. Mock mode returns a preset reasoning chain structure for testing and demonstration. However, mock mode analysis results are simulated data and should not be used in real clinical scenarios.

### Q: What medical record input formats are supported?

**A:** The system supports the following input formats:
- **JSON format medical record files**: Contains fields such as `patient_id`, `chief_complaint`, `history`, `physical_exam`, `lab_results`, `diagnosis`
- **Plain text medical records**: Input natural language medical record text via the `--text` parameter, and the system will automatically parse it

See the "Input Format Description" section in [docs/usage.md](docs/usage.md) for details.

### Q: How to add custom clinical guidelines?

**A:** Add guidelines in JSON format to the `data/sample_guidelines.json` file, or create a new JSON file in the `data/` directory. Guideline format example:

```json
{
  "guideline_id": "GL-006",
  "disease_name": "Disease Name",
  "standard_steps": [
    {
      "step_order": 1,
      "step_type": "Symptom",
      "description": "Step description",
      "required_evidence": ["Required evidence"]
    }
  ],
  "required_evidence": ["Overall required evidence"]
}
```

### Q: What is the batch processing limit?

**A:** There is no strict limit on batch processing; it mainly depends on:
- System memory size
- Guideline file size
- Analysis complexity of individual records

It is recommended to process no more than 1000 records per batch.

### Q: How to interpret the deviation score?

**A:** The deviation score (0-100) indicates that the lower the score, the more standardized the reasoning:
- **0-25 points**: Excellent - almost no deviation
- **26-50 points**: Good - minor deviations exist
- **51-75 points**: Fair - moderate deviations exist, improvement needed
- **76-100 points**: Poor - serious deviations exist, recommend reviewing the diagnostic process

### Q: Can the system's analysis results be used for clinical decision-making?

**A:** **No.** This system is only for **teaching assistance** and **research purposes** and cannot be used for actual clinical diagnostic decisions. The system's analysis results are for reference only. Junior physicians should use the system under the guidance of senior physicians, and final diagnostic decisions must be made by qualified licensed physicians.

### Q: Is medical record data uploaded or saved?

**A:** No. All medical record data is processed locally and is not uploaded to any external servers. If you configure an LLM API, medical record data will be sent to the corresponding API provider for processing. Please refer to the data privacy policies of each API provider.

### Q: What is the difference between TypeScript CLI and Python CLI?

**A:**
| Feature | Python CLI | TypeScript CLI |
|---------|------------|----------------|
| Dependency installation | pip (Python) | npm (Node.js) |
| Interactive mode | Text only | Interactive Q&A |
| Output styling | Basic colors | Rich colors + animations |
| Feature coverage | All features | Core features |
| Cross-platform | Windows/Linux/Mac | Windows/Linux/Mac |

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
