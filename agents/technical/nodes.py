from langchain_core.messages import SystemMessage, HumanMessage
from agents.technical.state import AgentState
from agents.technical.planning_agent import planner_agent
from agents.technical.analyst_agent import analyst_agent
from agents.technical.executor_agent import executor_agent
from agents.technical.coach_agent import coach_agent
from datetime import datetime
from core.database import (
    save_analysis,
    load_rules_from_db,
    get_last_analysis,
    add_rule_to_db,
)
import re
from agents.technical.tools import get_realtime_data


# 0. Loader Node: 初始化与加载记忆
def loader_node(state: AgentState):
    symbol = state.get("symbol")
    industry = state.get("industry")
    # 获取行业规则
    rules_data = load_rules_from_db(industry)
    # print(rules_data)
    p_rules = "\n".join([f"- {r}" for r in rules_data["planner_rules"]])
    e_rules = "\n".join([f"- {r}" for r in rules_data["executor_rules"]])

    # 获取上次分析结果

    last_analysis_data = {}
    last_analysis = get_last_analysis(symbol)
    if last_analysis and last_analysis.get("status", "") == "PENDING":
        last_analysis_data["status"] = last_analysis["status"]
        last_analysis_data["report"] = last_analysis["report"]
        last_analysis_data["raw_data"] = last_analysis["raw_data"]
        last_analysis_data["price"] = last_analysis["open_price"]
        last_analysis_data["created_at"] = last_analysis["created_at"]
        print("加载获取上次分析结果成功！")
    if not p_rules:
        p_rules = "暂无历史教训"
    if not e_rules:
        e_rules = "暂无特殊进化法则"
    return {
        "planner_rules": p_rules,
        "executor_rules": e_rules,
        "last_analysis_data": last_analysis_data,
    }


# 1. Planner Node: 生成计划
def planner_node(state: AgentState):
    task = state["task"]
    rules = state["planner_rules"]
    response = planner_agent.invoke(
        {
            "problem": task,
            "planning_rules": rules,
            "current_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    return {"plan": response, "current_step_index": 0}


# 2. Executor Node: 执行计划
def executor_node(state: AgentState):
    plan = state["plan"]
    logs = state.get("execution_logs", [])
    tool_history = state.get("tool_history", [])
    # 【新增】用来收集真实数据
    collected_data_parts = []

    for task in plan:
        print(f"⚙️ Executing : {task}")
        result, new_tools = executor_agent(task, "\n".join(logs), tool_history)
        collected_data_parts.append(result)
        logs.append(f"Task '{task}' done.")
        if new_tools:
            tool_history.extend(new_tools)
            # 去重 (可选，为了保险)
            tool_history = list(set(tool_history))

    # 【新增】拼成大字符串
    full_context = "\n\n".join(collected_data_parts)
    current_price = 0.0
    match = re.search(
        r"(?:现价|最新价|close|price)[:,：\s]+(\d+\.?\d*)", full_context, re.IGNORECASE
    )
    if match:
        current_price = float(match.group(1))

    # <--- 这里把真实数据传出去！
    return {
        "execution_logs": logs,
        "market_data": {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "raw_context": full_context,
        },
        "current_price": current_price,
        "tool_history": tool_history,
    }


# TODO: 需要优化，提取交易决策
# 3. Analyst Node: 分析市场走势
def analyst_node(state: AgentState):
    raw_context = state["market_data"].get("raw_context", "")
    # 获取变量
    symbol = state.get("symbol", "目标股票")
    rules = state.get("executor_rules", "无特殊规则")  # 进化后的规则
    current_price = state.get("current_price", 0)
    response = analyst_agent(symbol, raw_context, rules, industry=state.get("industry"))

    save_analysis(
        symbol=symbol,
        report=response,
        raw_data=raw_context,
        price=current_price,
        industry=state.get("industry"),
        # status="PENDING",
    )
    return {
        "final_report": response,
        "execution_logs": ["分析完成"],
    }


# 4. Coach Node: 复盘与进化
def coach_node(state: AgentState):
    last_analysis_data = state.get("last_analysis_data", {})
    if last_analysis_data.get("status", "") != "PENDING":
        print("⏩ 无需复盘，直接进入今日分析")
        return {"review_status": "SKIP"}

    symbol = state.get("symbol", "000895")
    realtime_data = get_realtime_data.invoke({"symbol": symbol})
    print(
        f"👓 [Coach] 开始复盘: {symbol} (日期: {last_analysis_data.get('created_at', '未知')})"
    )
    response = coach_agent.invoke(
        {
            "t_day_raw_data": last_analysis_data.get("raw_data", ""),
            "t_day_report": last_analysis_data.get("report", ""),
            "t_plus_1_result": realtime_data,
        }
    )
    if response.get("new_rule", "") != "NO_RULE":
        add_rule_to_db(
            rule_type="executor",
            new_rule_content=response.get("new_rule", ""),
            industry=state.get("industry", "GLOBAL"),
            source_symbol=symbol,
            reason=response.get("reason", ""),
        )
        print("✅ 复盘完成规则库更新:")
        print(f"评  价: {response.get('evaluation', '')}")
        print(f"新规则: {response.get('new_rule', '')}")
        print(f"原  因: {response.get('reason', '')}")
        return {}
    print(f"✅ 复盘完成，没有生成新的规则，评价: {response.get('evaluation', '')}")
    return {}


if __name__ == "__main__":
    print(loader_node({"symbol": "000895", "industry": "GLOBAL"}))
    # coach_node(loader_node({"symbol": "000895", "industry": "食品加工制造"}))
