# 📈 Technical Analysis Agent (技术分析智能体) 开发路线图

> 本文档详细规划了技术分析 Agent 从 Demo 到实战的落地路径。

## 📅 阶段一：基础设施搭建 (Foundation) - _Current Focus_

目标：让 Agent 能“看到”真实市场，并能“跑通”基本分析流程。

- [ ] **1.1 数据层封装 (Tushare Wrapper)**

  - 核心任务：将 `MarketDataProcessor.py` 改造为标准的 LangChain Tools。
  - 待实现工具：
    - `get_daily_kline(symbol, days=60)`: 获取日线数据（OHLCV）。
    - `get_weekly_kline(symbol, weeks=20)`: 获取周线数据（判断大趋势）。
    - `get_money_flow(symbol, days=10)`: 获取资金流向（主力/散户）。
    - `get_realtime_quote(symbol)`: 获取当前盘口五档数据。
  - _验收标准_：运行 `planning.py`，能正确抓取并打印出 601899 的最新价格和 K 线。

- [ ] **1.2 记忆系统持久化 (Memory Persistence)**

  - 核心任务：不再使用临时的 `.txt` 文件，改用结构化 JSON。
  - 文件设计：
    - `tech_agent_planner_rules.json`: 存储 Planner 的 SOP 经验。
    - `tech_agent_executor_rules.json`: 存储 Executor 的技术分析教训。
    - `tech_agent_history.json`: 存储每一次分析的快照（用于复盘）。

- [ ] **1.3 提示词工程 (Prompt Engineering)**
  - 核心任务：固化 `prompts.py` 中的模板。
  - 待办：
    - 完善 `TECHNICAL_ANALYSIS_SYSTEM_PROMPT`，确保评分标准清晰。
    - 增加 `{planning_rules}` 和 `{executor_rules}` 插槽机制。

---

## 📅 阶段二：进化闭环构建 (Evolution Loop)

目标：赋予 Agent “吃一堑长一智”的能力。

- [ ] **2.1 预测归档模块 (Recorder)**

  - 功能：每次分析结束后，自动将 `Report` + `Raw Data` + `Timestamp` 存入数据库。
  - 关键点：必须保留“当时的数据快照”，否则无法复盘（因为数据会变）。

- [ ] **2.2 验证模块 (Verifier)**

  - 功能：定时任务（如每天收盘后），检查 T-5 日前的预测记录。
  - 逻辑：
    - 预测涨 -> 实际涨 = ✅ Success (强化)
    - 预测涨 -> 实际跌 = ❌ Failure (触发 Coach)

- [ ] **2.3 教练模块 (Coach Agent)**
  - 功能：基于“双层反馈机制”进行归因。
  - 逻辑实现：
    - 能够区分 `Executor Fault` (看错) 和 `Planner Fault` (漏查)。
    - 调用 LLM 生成 `NEW_RULE` 并自动写入 JSON 规则库。

---

## 📅 阶段三：实战增强 (Enhancement)

目标：提升 Agent 的抗干扰能力和分析深度。

- [ ] **3.1 向量化案例库 (RAG Memory)**

  - 痛点：规则写在 Prompt 里容易超长。
  - 方案：建立 ChromaDB，存储“经典图形案例”（如“老鸭头”、“断头铡刀”）。
  - 流程：分析前先检索“相似历史图形”，让 LLM 照猫画虎。

- [ ] **3.2 意图识别增强 (Smart Planner)**
  - 功能：支持模糊查询。
  - 场景：
    - "分析 601899" -> 个股模式。
    - "找几只黄金股" -> 选股模式 (Scan -> Filter -> Analyze)。

---

## 🛠 开发清单 (To-Do List)

1.  **新建目录结构**：
    /stock_agent
    /data # 存储规则 json、历史记录
    /tools # tushare 封装
    /agents
    /tech_agent # 技术分析核心代码
    /coach_agent # 教练代码
    /utils # 通用工具
2.  **编写 `tools/market_data.py`** (优先)
3.  **编写 `agents/tech_agent/core.py`** (集成 Planner+Executor)
4.  **编写 `agents/coach_agent.py`** (实现复盘逻辑)
