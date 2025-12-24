import json
from langchain_core.messages import SystemMessage, HumanMessage
from .state import MacroState
from .tools import (
    get_news_info_global,
    MarketDataTool,
    MarketEnvironmentTool,
)
from .prompts import (
    POLICY_AGENT_USER_TEMPLATE,
    POLICY_AGENT_SYSTEM_PROMPT,
    MARKET_AGENT_USER_TEMPLATE,
    MARKET_AGENT_SYSTEM_PROMPT,
    ECONOMY_AGENT_SYSTEM_PROMPT,
    ECONOMY_AGENT_USER_TEMPLATE,
    MACRO_STRATEGIST_SYSTEM_PROMPT,
    MACRO_STRATEGIST_USER_TEMPLATE,
)
from core.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


def policy_analyst_node(state: MacroState):
    """【Policy Agent】: 政策/消息面分析"""
    print("\n--- 📜 Policy Agent 启动: 正在扫描宏观政策 ---")
    current_date = state.get("current_date")
    news_data = get_news_info_global()
    relevant_news = news_data.get("MACRO", []) + news_data.get("GLOBAL", [])

    if not relevant_news:
        formatted_news = f"【分析日期: {current_date}】\n当前时段无重大宏观政策新闻。"
    else:
        news_list = "\n".join([f"- {n}" for n in relevant_news])
        formatted_news = f"【分析日期: {current_date}】\n{news_list}"

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", POLICY_AGENT_SYSTEM_PROMPT),
            ("user", POLICY_AGENT_USER_TEMPLATE),
        ]
    )
    chain = prompt | get_llm() | JsonOutputParser()
    print(f"开始分析 {len(relevant_news)} 条宏观/全球关键新闻...")
    analysis_result = chain.invoke({"policy_news": formatted_news})
    print("✅ Policy 分析完成")
    return {"policy_report": analysis_result}


def market_analyst_node(state: MacroState):
    """【Market Agent】: 市场/资金面分析"""
    print("\n--- 💸 Market Agent 启动: 正在扫描市场资金 ---")
    current_date = state.get("current_date")
    market_snapshot = MarketDataTool().get_market_snapshot()
    print("数据格式化完成，开始分析...")
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", MARKET_AGENT_SYSTEM_PROMPT),
            ("user", MARKET_AGENT_USER_TEMPLATE),
        ]
    )
    chain = prompt | get_llm() | JsonOutputParser()
    analysis_result = chain.invoke(
        {"market_snapshot": market_snapshot, "current_date": current_date}
    )
    print("✅ Market 分析完成")
    return {"market_report": analysis_result}


def economy_analyst_node(state: MacroState):
    """【Economy Agent】: 经济/基本面分析"""
    print("\n--- 📊 Economy Agent 启动: 正在扫描经济周期 ---")
    current_date = state.get("current_date")
    economy_snapshot = MarketEnvironmentTool().get_environment_snapshot()
    print("数据格式化完成，开始分析...")
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", ECONOMY_AGENT_SYSTEM_PROMPT),
            ("user", ECONOMY_AGENT_USER_TEMPLATE),
        ]
    )
    chain = prompt | get_llm() | JsonOutputParser()
    analysis_result = chain.invoke(
        {"economy_snapshot": economy_snapshot, "current_date": current_date}
    )
    print("✅ Economy 分析完成")
    return {"economy_report": analysis_result}


def macro_strategist_node(state: MacroState):
    """【Macro Strategist】: 宏观策略总监汇总"""
    print("\n--- 🧠 Macro Strategist (CIO) 启动: 正在制定最终策略 ---")
    current_date = state.get("current_date")
    policy_report = state.get("policy_report", {})
    market_report = state.get("market_report", {})
    economy_report = state.get("economy_report", {})
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", MACRO_STRATEGIST_SYSTEM_PROMPT),
            ("user", MACRO_STRATEGIST_USER_TEMPLATE),
        ]
    )
    chain = prompt | get_llm() | JsonOutputParser()
    final_report = chain.invoke(
        {
            "current_date": current_date,
            "policy_report": json.dumps(policy_report, indent=2, ensure_ascii=False),
            "market_report": json.dumps(market_report, indent=2, ensure_ascii=False),
            "economy_report": json.dumps(economy_report, indent=2, ensure_ascii=False),
        }
    )
    print("✅ Macro Strategist 分析完成")
    return {"final_report": final_report}


if __name__ == "__main__":
    policy_report = policy_analyst_node({})
    market_report = market_analyst_node({})
    economy_report = economy_analyst_node({})
    final_report = macro_strategist_node(
        {
            "policy_report": policy_report,
            "market_report": market_report,
            "economy_report": economy_report,
        }
    )
    print(final_report)
