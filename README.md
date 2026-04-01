# 等级评审达标路径推理器

## 项目简介

等级评审达标路径推理器是一款面向医院等级评审（特别是二级/三级医院评审）的辅助决策工具。该工具将评审标准建模为知识图谱，输入医院当前自评数据后，通过图推理算法计算「距达标还差几步」和「最优补充顺序」，输出带优先级排序的达标路径图。

## 核心功能

- **评审标准结构化解析**：将条款文本解析为机器可处理的结构化数据
- **知识图谱构建**：用有向无环图（DAG）表示条款间的依赖关系
- **拓扑排序推理**：计算条款执行的先后顺序
- **关键路径分析**：识别影响整体达标时间的关键节点
- **多目标优化**：在时间最小化、风险最小化、成本最小化之间权衡
- **What-if 模拟**：支持「如果放弃条款X，还能否达标」等假设分析
- **HTML 可视化**：生成交互式依赖图和甘特图
- **LLM 报告生成**：生成通俗易懂的叙事化达标报告

## 技术架构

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
   │  输出    │           │ 可视化    │          │   报告    │
   └─────────┘           └──────────┘          └───────────┘
```

### 技术栈

- **Python**：知识图谱构建（NetworkX）、推理引擎、LLM 报告生成
- **TypeScript/Node.js**：CLI 用户界面
- **D3.js**：HTML 可视化
- **支持的 LLM 后端**：OpenAI GPT 系列、Anthropic Claude 系列、Google Gemini 系列

## 目录结构

```
grade-review-planner/
├── src/                    # Python 源代码
│   ├── knowledge_graph/    # 知识图谱模块
│   ├── reasoning_engine/   # 推理引擎
│   ├── llm_reporter/       # LLM 报告生成
│   ├── visualizers/        # 可视化模块
│   └── ...
├── data/                   # 评审标准和示例数据
│   ├── standards/          # 评审标准
│   ├── hospitals/          # 医院自评数据
│   └── examples/           # 示例报告
├── templates/              # HTML/Markdown 模板
├── tests/                  # 测试文件
├── bin/                     # Node.js CLI 入口
└── ...
```

## 快速开始

### 安装依赖

```bash
# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
npm install
```

### 基本使用

```bash
# 初始化项目
node bin/cli.js init my-hospital-review

# 加载评审标准
node bin/cli.js load-standard --file data/standards/sample_grade_standard.json

# 加载医院自评数据
node bin/cli.js load-hospital --file data/hospitals/sample_hospital.json

# 执行分析
node bin/cli.js analyze --standard data/standards/sample_grade_standard.json --hospital data/hospitals/sample_hospital.json

# 生成 HTML 可视化
node bin/cli.js visualize --output ./output

# 生成 LLM 报告
node bin/cli.js report --format html --output ./output/report.html
```

## 适用场景

- 医院等级评审准备阶段的自评与差距分析
- 评审材料准备进度的跟踪与管理
- 科室迎评工作的优先级排序
- 迎评冲刺期的资源调配参考

## 输出示例

- **JSON 格式**：结构化的达标路径和风险分析
- **HTML 报告**：交互式依赖图 + 甘特图
- **Markdown 报告**：适合打印和内部传阅

## 输出格式说明

### JSON 输出格式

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
      "name": "核心条款名称",
      "status": "unmet",
      "priority": "high",
      "dependencies": ["C1.1.1"],
      "estimated_effort": "3 days"
    }
  ],
  "recommendations": [
    {
      "clause_id": "C2.1.1",
      "action": "建议的具体行动",
      "reason": "推荐理由"
    }
  ],
  "risk_alerts": [
    {
      "clause_id": "C1.3.1",
      "risk_level": "high",
      "description": "风险描述"
    }
  ]
}
```

### HTML 报告内容

- **依赖关系图**：D3.js 力导向图，展示条款间的依赖关系
- **节点颜色**：
  - 🟢 绿色：已达标
  - 🟡 黄色：部分达标
  - 🔴 红色：未达标
  - ⚫ 灰色：未知
- **关键路径**：红色高亮连线
- **甘特图**：显示各条款预计完成时间线

### Markdown 报告结构

```markdown
# 等级评审达标分析报告

## 执行摘要
[总体达标情况概览]

## 达标状态总览
| 条款编号 | 条款名称 | 状态 | 风险等级 |
|---------|---------|------|---------|
| C1.1.1  | xxx     | ✅达标 | 低      |

## 关键路径
[关键路径说明]

## 风险告警
[需要重点关注的条款]

## 推荐行动清单
1. 优先处理 xxx（条款 C1.1.1）
2. 其次处理 xxx（条款 C2.1.1）
```

## 常见问题（FAQ）

### Q1: 如何获取 API Key？

- **OpenAI**：访问 https://platform.openai.com/api-keys
- **Anthropic**：访问 https://console.anthropic.com/settings/keys
- **Google Gemini**：访问 https://makersuite.google.com/app/apikey

将获取的 Key 写入 `.env` 文件：
```bash
OPENAI_API_KEY=sk-xxxx
# 或
ANTHROPIC_API_KEY=sk-ant-xxxx
```

### Q2: 标准数据格式是怎样的？

评审标准采用 JSON 格式，主要字段：

```json
{
  "id": "C1.1.1",
  "name": "条款名称",
  "level": "core",        // core: 核心条款, basic: 基本条款, optional: 可选条款
  "weight": 1.0,          // 相对工作量权重
  "dependencies": [],     // 前置条款 ID 列表
  "required_data": [],    // 所需数据项
  "criteria": "达标条件描述"
}
```

### Q3: 推理结果如何解读？

- **completion_rate**：整体达标率，0.0-1.0
- **critical_path**：关键路径，这些条款延迟会导致整体延期
- **priority**：条款优先级，high/medium/low
- **estimated_effort**：预估工作量

### Q4: What-if 模拟如何使用？

在 `analyze` 命令中添加约束参数：

```bash
# 设置时间约束（天数）
node bin/cli.js analyze --constraint days=30

# 设置并行度（可同时处理的任务数）
node bin/cli.js analyze --constraint parallelism=3
```

### Q5: 支持离线使用吗？

- **基础分析功能**（拓扑排序、关键路径、HTML/Markdown 报告）：无需 API Key，完全离线可用
- **LLM 报告生成**：需要配置 API Key，支持 OpenAI/Anthropic/Gemini 任一后端

## 如何贡献标准数据

欢迎医院、信息化厂商、研究机构贡献评审标准数据！

### 数据贡献方式

1. **Fork 本项目**
2. **在 `data/standards/` 目录下添加新标准文件**（命名格式：`your_org_standard.json`）
3. **参考现有标准格式**（见上方「标准数据格式」）
4. **提交 Pull Request**

### 数据格式要求

- 必须为有效的 JSON 格式
- 条款 ID 必须唯一
- 依赖关系不能形成环（系统会检测并拒绝）
- `level` 字段必填：`core` | `basic` | `optional`
- 敏感数据（如真实医院信息）请务必脱敏

### 贡献激励

- 被采纳的标准数据将列入 README 贡献者名单
- 优质数据贡献者可获得本项目的致谢

## 配置说明

复制 `.env.example` 为 `.env` 并配置 API Key：

```bash
cp .env.example .env
```

支持的 LLM 后端：OpenAI GPT 系列、Anthropic Claude 系列、Google Gemini 系列。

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
