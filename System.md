# 🧬 Evolutionary Quant System (进化型量化投研系统)

> 一个基于多智能体协作（Multi-Agent Collaboration）与自我进化机制（Self-Evolution）的专业级 AI 投研平台。

## 🎯 项目愿景

构建一个能够像顶级对冲基金一样思考的 AI 系统。它不依赖单一策略，而是通过多个垂直领域的专家 Agent 协同工作，结合 **“执行-反馈-进化”** 闭环，在实战中不断积累经验，自动修正分析逻辑，实现真正的 Alpha 收益。

---

## 🏗 全局架构 (Global Architecture)

本项目采用 **“松耦合流水线 (Loosely Coupled Pipeline)”** 架构。这是一种结合了“线性筛选漏斗”与“混合专家反馈”的先进模式，既保证了投资逻辑的严谨性（自上而下），又保留了系统的灵活性（自下而上）。

### 🏭 投资流水线 (The Investment Funnel)

系统按照 **择时 -> 择道 -> 择质 -> 择点** 的顺序进行层层过滤，但各层级允许一定程度的独立信号上报。

```mermaid
graph TD
    Data[全市场数据] --> Macro[🌍 宏观分析 Agent]

    subgraph "Layer 1: Timing [择时]"
        Macro -->|输出: 市场状态 & 仓位建议| Industry
        Macro -->|输出: 风险预警| PM
    end

    subgraph "Layer 2: Selection [择道]"
        Industry[🏭 行业分析 Agent] -->|输入: 宏观主线| IndustryOutput
        Industry -->|输出: 领涨板块 & 避险板块| Fundamental
    end

    subgraph "Layer 3: Picking [择质]"
        Fundamental[🏢 财报/估值 Agent] -->|输入: 目标板块| Technical
        Fundamental -->|输出: 核心股票池 Watchlist| Technical
        Fundamental -->|独立发现: 业绩爆增股| PM
    end

    subgraph "Layer 4: Trading [择点]"
        Technical[📈 技术分析 Agent] -->|输入: 股票池| TechnicalOutput
        Technical -->|输出: 买卖点 & 止损位| PM
    end

    subgraph "Layer 5: Decision [决策]"
        PM[🦁 基金经理 Agent] -->|综合加权| Final[最终交易指令]
    end

    subgraph "Evolution [进化闭环]"
        Final -->|T+1 复盘| Coach[🧬 进化教练]
        Coach -->|优化 Prompt| Macro
        Coach -->|优化 Prompt| Technical
    end
```

## 🧩 核心组件详解

### 1. 🦁 Portfolio Manager (基金经理 / 最终把关人)

- **角色**：**The Gatekeeper** (不再只是任务分发者，而是最终签字人)。
- **职责**：
  - **混合信号决策**：当 Macro 说空仓但 Fundamental 发现“十倍股”时，决定是否轻仓试错。
  - **动态风控**：根据 Macro 的风险评分，动态调整 Technical Agent 申报的仓位大小。
  - **组合管理**：确保持仓分散度，避免单一板块风险过高。

### 2. 🤖 Expert Agents (流水线专家)

每个 Agent 都是独立的 **Planner + Executor** 闭环，拥有专属工具箱。

| 顺序   | Agent 名称                                    | 核心输入数据 (Input)                                                                                                                  | 分析逻辑与任务 (Process)                                                                                     | 输出产物 (Output)                                                                                     |
| :----- | :-------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------- |
| **L1** | **宏观分析 Agent**<br>_(The Scout)_           | 1. **政策新闻**: 央行/财政部/证监会文件<br>2. **市场情绪**: 涨跌家数比、连板高度、成交量<br>3. **资金流向**: 北向资金、主力资金净流入 | **定性判断**: 市场现在是冷是热？政策是呵护还是打压？资金是进场还是离场？<br>_注: 不直接定仓位，只给环境评分_ | 1. `Market_Sentiment`: 贪婪/恐慌/中性<br>2. `Policy_Signal`: 宽松/紧缩<br>3. `Macro_Score`: 0-100 分  |
| **L2** | **行业分析 Agent**<br>_(The Sector Picker)_   | 1. **L1 的宏观主线** (如: 政策利好科技)<br>2. **板块涨幅榜**: 行业/概念涨幅 Top5<br>3. **行业研报**: 机构对景气度的预测               | **赛道筛选**: 结合宏观风向，寻找资金合力最强的板块。<br>_例如: 宏观说利好科技 + 资金在买半导体 = 锁定半导体_ | 1. `Target_Sectors`: 重点进攻板块 (e.g. ["半导体", "CPO"])<br>2. `Avoid_Sectors`: 规避板块            |
| **L3** | **财报/估值 Agent**<br>_(The Fundamentalist)_ | 1. **L2 选定的板块**<br>2. **财务报表**: 营收/净利增长率、ROE、现金流<br>3. **估值数据**: PE/PB/PEG                                   | **个股精选**: 在好赛道里挑好公司。排除业绩雷，寻找低估值高成长的龙头。                                       | 1. `Core_Watchlist`: 核心股票池 (e.g. ["中芯国际", "北方华创"])<br>2. `Fundamental_Score`: 基本面评分 |
| **L4** | **技术分析 Agent**<br>_(The Trader)_          | 1. **L3 的股票池**<br>2. **K 线行情**: 日线/周线/分时数据<br>3. **技术指标**: MACD, KDJ, BOLL, 成交量                                 | **择时交易**: 寻找买卖点。识别突破、回调支撑、顶底背离。<br>_注: 只有到了这一步才决定具体买多少_             | 1. `Trade_Signal`: BUY/SELL/HOLD<br>2. `Entry_Price`: 建议买入价<br>3. `Stop_Loss`: 止损价            |

### 🔎 Deep Dive: Agent 内部架构详解

#### 🌍 L1: Macro Agent (三位一体)

_核心任务：择时 (Timing)_

```mermaid
graph LR
    subgraph Macro_Trinity [Macro Agent 内部]
        Policy[📜 政策/消息 Agent] --> Summary[🧠 宏观策略官]
        Market[💸 市场/资金 Agent] --> Summary
        Economy[📊 经济/基本面 Agent] --> Summary

        Summary --> Output[Macro Score & Risk]
    end
```

#### 🏭 L2: Industry Agent (双核驱动)

_核心任务：择道 (Selection) —— 寻找“资金”与“逻辑”的共振点_

```mermaid
graph LR
    subgraph Industry_Trinity [Industry Agent 内部]
        Input[Macro Signals] --> Strategist

        Momentum[📈 趋势/资金 Agent] -->|提供: 强势板块| Strategist
        Logic[📰 逻辑/情报 Agent] -->|提供: 上涨理由| Strategist

        Strategist[🧠 行业策略官] -->|取交集: 既强又有理| Output[Target Sectors]
    end
```

#### 🏢 L3: Fundamental Agent (QVG 模型)

_核心任务：择质 (Picking) —— 优中选优，排雷避险_

> **特别说明**: 该层级具备 **"Long-Context Analysis"** 能力，能深入阅读上市公司年报/季报的非结构化文本（如管理层讨论、风险提示），而不仅仅是分析财务指标。

| 子智能体                    | 角色                   | 任务                                                                                                                  |
| :-------------------------- | :--------------------- | :-------------------------------------------------------------------------------------------------------------------- |
| **Financial Quality Agent** | **"审计师" (Auditor)** | **排雷**。只看风险。审计近 3-5 年财务报表，并**深度阅读年报文本**，剔除造假、高负债、现金流差及管理层诚信存疑的公司。 |
| **Valuation Agent**         | **"精算师" (Actuary)** | **比价**。只看价格。分析 PE/PB 分位点，判断当前股价是否具备安全边际。                                                 |
| **Growth Hunter**           | **"星探" (Scout)**     | **看未来**。只看成长。分析机构预测和业绩预告，寻找超预期增长的潜力股。                                                |

#### 📈 L4: Technical Agent (TOV 模型)

_核心任务：择点 (Action) —— 精确打击，知行合一_

| 子智能体               | 角色                  | 任务                                                         |
| :--------------------- | :-------------------- | :----------------------------------------------------------- |
| **Trend Follower**     | **"顺势交易者"**      | **定方向**。基于均线和 MACD 判断大趋势是多头还是空头。       |
| **Pattern Recognizer** | **"图形分析师"**      | **找形态**。识别 K 线形态（如双底、头肩顶）和背离信号。      |
| **Order Executor**     | **"操盘手" (Trader)** | **扣扳机**。结合上述信号，计算具体的买入价、止盈价和止损价。 |

---

## 🛠 设计理念：松耦合 (Loose Coupling)

为了避免“上一层出错导致全线停摆”的僵化问题，系统引入以下机制：

1.  **Watchlist (观察池) 机制**:
    - 即使 Macro 建议空仓，Fundamental Agent 依然会运行，维护一份“极品股票池”。一旦风向转暖，PM 可立即从池中取票，无需重新扫描。
2.  **独立信号上报 (Bottom-Up Signal)**:
    - 允许底层 Agent 越级上报“重大机遇”。例如 Fundamental Agent 发现某公司发布重组公告，可直接触发 PM 的紧急决策，不受 Macro 悲观情绪的完全压制。
3.  **模块化开发**:
    - 每个 Agent 可独立运行、独立测试。开发顺序建议：**Macro (已完成) -> Technical -> Industry -> Fundamental -> PM**。

---

## 📂 当前实现进度

- [x] **宏观分析 Agent (Macro)**
  - `tools.py`: 集成 Policy, Index, Sentiment, Capital Flow (北向/主力) 数据。
  
  - `prompts.py`: 专业的宏观对冲基金策略师提示词。
  
  - `graph.py`: 基础工作流。
  
    全流程已经实现，北向资金等数据暂缺（待完善）
  
- [ ] **技术分析 Agent (Technical)**
  - 基础框架已搭建，需对接实时行情与 TA-Lib。
  
- [ ] **行业/财报/估值 Agent** (待开发)

- [ ] **基金经理 Agent (PM)** (待开发)

---

## 🔮 长期路线图

1.  **知识库向量化 (RAG)**: 将“历史复盘记录”存入向量库，遇到相似行情时自动调取历史经验。
2.  **多模态分析**: 引入 GPT-4V 直接读取 K 线图表形态，辅助技术分析。
3.  **回测系统**: 对接 Backtrader，对 Agent 产生的历史信号进行盈亏模拟。
