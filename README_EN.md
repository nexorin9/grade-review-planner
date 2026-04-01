# Grade Review Path Planner

## Project Overview

Grade Review Path Planner is a decision-support tool designed for hospital grade certification review (especially for secondary/tertiary hospital accreditation). The tool models review standards as a knowledge graph; after inputting the hospital's current self-assessment data, it uses graph reasoning algorithms to calculate "how many steps away from compliance" and "the optimal supplement sequence," outputting a prioritized compliance path diagram.

## Core Features

- **Structured Parsing of Review Standards**: Parses clause text into machine-processable structured data
- **Knowledge Graph Construction**: Uses a directed acyclic graph (DAG) to represent dependencies between clauses
- **Topological Sort Reasoning**: Calculates the execution sequence of clauses
- **Critical Path Analysis**: Identifies key nodes affecting overall compliance timeline
- **Multi-Objective Optimization**: Balances time minimization, risk minimization, and cost minimization
- **What-if Simulation**: Supports hypothetical analysis such as "If we abandon clause X, can we still pass?"
- **HTML Visualization**: Generates interactive dependency graphs and Gantt charts
- **LLM Report Generation**: Produces easy-to-understand narrative compliance reports

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      TypeScript/Node.js CLI                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐│
│  │   init   │  │  analyze │  │ report   │  │    visualize     ││
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────────┬─────────┘│
└───────┼────────────┼─────────────┼─────────────────┼───────────┘
        │            │             │                 │
        ▼            ▼             ▼                 │
┌─────────────────────────────────────────────────────▼───────────┐
│                         Python Core Engine                      │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐ │
│  │ Standard Parser │  │ Knowledge Graph│  │  Reasoning Engine  │ │
│  │ (条款解析器)     │  │   (知识图谱)    │  │    (推理引擎)       │ │
│  └───────┬────────┘  └───────┬────────┘  └─────────┬──────────┘ │
│          └────────────────────┼────────────────────┘            │
│                               ▼                                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │              LLM Reporter (LLM 报告生成)                     │ │
│  │   Summary │ Gap Analysis │ Path Recommendation │ Risk     │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
   ┌─────────┐           ┌──────────┐          ┌───────────┐
   │   JSON  │           │   HTML   │          │ Markdown  │
   │  Output │           │Visualize │          │   Report  │
   └─────────┘           └──────────┘          └───────────┘
```

### Tech Stack

- **Python**: Knowledge graph construction (NetworkX), reasoning engine, LLM report generation
- **TypeScript/Node.js**: CLI user interface
- **D3.js**: HTML visualization
- **Supported LLM Backends**: OpenAI GPT series, Anthropic Claude series, Google Gemini series

## Directory Structure

```
grade-review-planner/
├── src/                    # Python source code
│   ├── knowledge_graph/    # Knowledge graph module
│   ├── reasoning_engine/   # Reasoning engine
│   ├── llm_reporter/       # LLM report generation
│   ├── visualizers/        # Visualization module
│   └── ...
├── data/                   # Review standards and sample data
│   ├── standards/          # Review standards
│   ├── hospitals/          # Hospital self-assessment data
│   └── examples/           # Sample reports
├── templates/              # HTML/Markdown templates
├── tests/                  # Test files
├── bin/                     # Node.js CLI entry
└── ...
```

## Quick Start

### Install Dependencies

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
npm install
```

### Basic Usage

```bash
# Initialize project
node bin/cli.js init my-hospital-review

# Load review standards
node bin/cli.js load-standard --file data/standards/sample_grade_standard.json

# Load hospital self-assessment data
node bin/cli.js load-hospital --file data/hospitals/sample_hospital.json

# Execute analysis
node bin/cli.js analyze --standard data/standards/sample_grade_standard.json --hospital data/hospitals/sample_hospital.json

# Generate HTML visualization
node bin/cli.js visualize --output ./output

# Generate LLM report
node bin/cli.js report --format html --output ./output/report.html
```

## Use Cases

- Self-assessment and gap analysis during hospital grade certification preparation
- Tracking and managing progress of review material preparation
- Prioritizing department-level review preparation work
- Resource allocation reference during final review sprint

## Output Examples

- **JSON Format**: Structured compliance paths and risk analysis
- **HTML Report**: Interactive dependency graph + Gantt chart
- **Markdown Report**: Suitable for printing and internal distribution

## Output Format Specification

### JSON Output Format

```json
{
  "summary": {
    "total_clauses": 50,
    "met_clauses": 30,
    "partially_met": 10,
    "unmet_clauses": 10,
    "completion_rate": 0.7
  },
  "critical_path": ["C1.2.1", "C1.2.2", "C1.3.1"],
  "unmet_clauses": [
    {
      "id": "C2.1.1",
      "name": "Core clause name",
      "status": "unmet",
      "priority": "high",
      "dependencies": ["C1.1.1"],
      "estimated_effort": "3 days"
    }
  ],
  "recommendations": [
    {
      "clause_id": "C2.1.1",
      "action": "Recommended specific action",
      "reason": "Recommendation rationale"
    }
  ],
  "risk_alerts": [
    {
      "clause_id": "C1.3.1",
      "risk_level": "high",
      "description": "Risk description"
    }
  ]
}
```

### HTML Report Contents

- **Dependency Graph**: D3.js force-directed graph showing dependencies between clauses
- **Node Colors**:
  - 🟢 Green: Compliant
  - 🟡 Yellow: Partially compliant
  - 🔴 Red: Non-compliant
  - ⚫ Gray: Unknown
- **Critical Path**: Red highlighted connections
- **Gantt Chart**: Shows estimated completion timeline for each clause

### Markdown Report Structure

```markdown
# Grade Review Compliance Analysis Report

## Executive Summary
[Overall compliance overview]

## Compliance Status Overview
| Clause ID | Clause Name | Status | Risk Level |
|---------|---------|------|---------|
| C1.1.1  | xxx     | ✅ Compliant | Low      |

## Critical Path
[Critical path explanation]

## Risk Alerts
[Clauses requiring attention]

## Recommended Action List
1. Prioritize xxx (Clause C1.1.1)
2. Then address xxx (Clause C2.1.1)
```

## FAQ

### Q1: How to obtain an API Key?

- **OpenAI**: Visit https://platform.openai.com/api-keys
- **Anthropic**: Visit https://console.anthropic.com/settings/keys
- **Google Gemini**: Visit https://makersuite.google.com/app/apikey

Write the obtained key to the `.env` file:
```bash
OPENAI_API_KEY=sk-xxxx
# or
ANTHROPIC_API_KEY=sk-ant-xxxx
```

### Q2: What is the standard data format?

The review standards use JSON format with main fields:

```json
{
  "id": "C1.1.1",
  "name": "Clause name",
  "level": "core",        // core: core clause, basic: basic clause, optional: optional clause
  "weight": 1.0,          // Relative workload weight
  "dependencies": [],     // List of prerequisite clause IDs
  "required_data": [],    // Required data items
  "criteria": "Compliance condition description"
}
```

### Q3: How to interpret reasoning results?

- **completion_rate**: Overall compliance rate, 0.0-1.0
- **critical_path**: Critical path - delays in these clauses will delay the overall timeline
- **priority**: Clause priority, high/medium/low
- **estimated_effort**: Estimated workload

### Q4: How to use What-if simulation?

Add constraint parameters to the `analyze` command:

```bash
# Set time constraint (days)
node bin/cli.js analyze --constraint days=30

# Set parallelism (number of tasks that can be processed simultaneously)
node bin/cli.js analyze --constraint parallelism=3
```

### Q5: Is offline usage supported?

- **Basic analysis functions** (topological sort, critical path, HTML/Markdown reports): No API Key required, fully offline
- **LLM report generation**: Requires API Key configuration, supports any one of OpenAI/Anthropic/Gemini backends

## How to Contribute Standard Data

We welcome hospitals, IT vendors, and research institutions to contribute review standard data!

### Contribution Methods

1. **Fork this project**
2. **Add new standard files in `data/standards/`** (naming format: `your_org_standard.json`)
3. **Refer to existing standard format** (see "Standard Data Format" above)
4. **Submit Pull Request**

### Data Format Requirements

- Must be valid JSON format
- Clause IDs must be unique
- Dependencies cannot form loops (system will detect and reject)
- `level` field is required: `core` | `basic` | `optional`
- Sensitive data (such as real hospital information) must be de-identified

### Contribution Incentives

- Adopted standard data will be listed in the README contributor list
- Quality data contributors will receive acknowledgment in this project

## Configuration

Copy `.env.example` to `.env` and configure your API Key:

```bash
cp .env.example .env
```

Supported LLM backends: OpenAI GPT series, Anthropic Claude series, Google Gemini series.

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
