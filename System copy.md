# 🧬 Evolutionary Quant System (进化型量化投研系统)

> 一个基于多智能体协作（Multi-Agent Collaboration）与自我进化机制（Self-Evolution）的专业级 AI 投研平台。

## 🎯 项目愿景

构建一个能够像顶级对冲基金一样思考的 AI 系统。它不依赖单一策略，而是通过多个垂直领域的专家 Agent 协同工作，结合 **“执行-反馈-进化”** 闭环，在实战中不断积累经验，自动修正分析逻辑，实现真正的 Alpha 收益。

---

## 🏗 全局架构 (Global Architecture)

本项目采用 **混合专家系统 (Mixture of Experts)** 架构，由顶层决策者和底层专家群组成：

graph TD
User[用户指令] --> PM[🦁 基金经理 Agent]

    subgraph Expert Agents [专家智囊团]
        PM -->|派活| Tech[📈 技术分析 Agent]
        PM -->|派活| Macro[🌍 宏观分析 Agent]
        PM -->|派活| Fundamental[🏢 财报分析 Agent]
        PM -->|派活| Valuation[💰 估值分析 Agent]
        PM -->|派活| Industry[🏭 行业分析 Agent]
    end

    Tech -->|信号: 买入 (Conf: 0.8)| PM
    Macro -->|信号: 观望 (Conf: 0.6)| PM
    Fundamental -->|信号: 强买 (Conf: 0.9)| PM

    PM -->|加权决策 & 仓位控制| FinalDecision[最终交易指令]

    subgraph Evolution Loop [进化闭环]
        FinalDecision -->|T+N日 验证| Market[市场真实走势]
        Market -->|反馈| Coach[🧬 进化教练]
        Coach -->|归因分析: 是谁看错了?| Tech
        Coach -->|归因分析: 是谁看错了?| Fundamental
    end---

## 🧩 核心组件详解

### 1. 🦁 Portfolio Manager (基金经理 / 顶层决策)

- **职责**：意图识别、任务分发、多因子加权决策、风险控制。
- **逻辑**：不处理原始数据，而是综合各专家 Agent 的报告与置信度。
- **场景**：当技术面看涨但宏观面看跌时，依据当前市场环境（如牛/熊市）动态调整各专家的权重。

### 2. 🤖 Expert Agents (垂类专家群)

每个 Agent 都是独立的 **Planner + Executor** 闭环，拥有专属的工具箱和进化记忆。

| Agent 名称         | 专注领域              | 核心工具             | 进化方向                       |
| :----------------- | :-------------------- | :------------------- | :----------------------------- |
| **技术分析 Agent** | K 线/均线/量能/资金流 | Tushare 行情, TA-Lib | 识别假突破、钝化、背离陷阱     |
| **宏观分析 Agent** | 利率/CPI/政策/汇率    | 新闻 API, 美联储数据 | 理解政策传导机制、市场情绪周期 |
| **财报分析 Agent** | 营收/利润/现金流/杜邦 | 财务报表 API         | 识别财务造假、透视盈利质量     |
| **估值分析 Agent** | PE/PB/DCF/股息率      | 估值模型计算器       | 修正估值锚点、判断安全边际     |
| **行业分析 Agent** | 产业链/供需/竞争格局  | 研报库, 行业数据     | 洞察行业景气度轮动             |

### 3. 🧬 Evolutionary Mechanism (进化机制)

这是系统的核心护城河。每个专家 Agent 都配备一个 **Coach (教练)**。

- **战术进化 (Tactical Evolution)**: 修正 Executor 的分析逻辑（如：更新 Prompt 中的评分标准）。
- **战略进化 (Strategic Evolution)**: 修正 Planner 的规划逻辑（如：增加缺失的查询步骤）。
- **双层反馈**:
  - `Executor Fault`: 有数据没看懂 -> 优化分析能力。
  - `Planner Fault`: 没去查关键数据 -> 优化信息搜集范围。

---

## 🔄 单体 Agent 工作流 (以技术分析为例)

graph TD
Input[任务] --> Planner
Planner -->|SOP| Executor

    subgraph ReAct Loop
        Executor -->|Step 1: Get Data| MarketData
        Executor -->|Step 2: Analyze| Rules[进化规则库]
        MarketData & Rules --> Report
    end

    Report -->|存档| DB
    DB -->|验证| Coach
    Coach -->|生成新规则| Rules
    Coach -->|生成新SOP| Planner## 📂 当前实现进度

- [x] **技术分析 Agent (已完成)**
  - `planning.py`: ReAct 规划与执行框架
  - `prompts.py`: 深度技术分析模板
  - `evolutionary_tech_agent.py`: 规则自我进化逻辑
- [ ] **数据基础设施**
  - `MarketDataProcessor.py`: Tushare 接口封装 (进行中)
- [ ] **其他专家 Agent** (待开发)
- [ ] **基金经理 Agent** (待开发)

---

## 🔮 长期路线图

1. **知识库向量化 (RAG)**: 将“失败案例”存入向量库，实现基于相似历史情境的 Case-based Reasoning。
2. **多模态分析**: 引入视觉模型 (GPT-4V) 直接看 K 线图表，而不只是处理数字。
3. **回测系统**: 对接 Backtrader，验证进化后策略的超额收益。

## 开发目录结构

PortfolioManager/
├── .env # 环境变量 (API Keys)
├── langgraph.json # LangGraph 配置文件
├── pyproject.toml # 项目依赖管理 (推荐迁移到此)
├── README.md
├── System.md # 系统设计文档
│
├── core/ # [核心层] 通用基础组件
│ ├── **init**.py
│ ├── llm.py # LLM 模型工厂 (统一管理 OpenAI/Anthropic/Qwen 等)
│ ├── state.py # 全局状态定义 (PortfolioState, AgentState)
│ ├── messages.py # 消息类型定义
│ └── database.py # 数据库连接与持久化逻辑
│
├── data_provider/ # [数据层] 数据获取与处理
│ ├── **init**.py
│ ├── tushare_api.py # Tushare 接口封装
│ ├── macro_data.py # 宏观数据接口
│ └── news_api.py # 新闻/财报数据接口
│
├── agents/ # [智能体层] 具体的 Agent 实现
│ ├── **init**.py
│ ├── supervisor/ # 🦁 基金经理 (PM)
│ │ ├── **init**.py
│ │ ├── graph.py # PM 的决策图逻辑
│ │ └── prompts.py
│ │
│ ├── technical/ # 📈 技术分析 Agent (已部分完成)
│ │ ├── **init**.py
│ │ ├── graph.py # 技术分析子图
│ │ ├── tools.py # 技术指标计算工具
│ │ ├── prompts.py
│ │ └── evolution.py # 进化逻辑 (Coach)
│ │
│ ├── fundamental/ # 🏢 财报分析 Agent
│ │ ├── ...
│ │
│ └── macro/ # 🌍 宏观分析 Agent
│ ├── ...
│
├── memory/ # [记忆层] 进化与经验存储
│ ├── **init**.py
│ ├── vector_store.py # 向量数据库 (RAG)
│ └── rules_db.py # 进化规则库 (JSON/SQL)
│
└── utils/ # [工具层] 通用辅助函数
├── **init**.py
├── logger.py # 日志模块
└── backtest.py # 回测接口适配
