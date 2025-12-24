from core.llm import get_llm
from langchain_core.messages import SystemMessage, HumanMessage
from agents.technical.tools import *
from agents.technical.prompts import EXECUTOR_SYSTEM_PROMPT
from typing import List, Tuple

tools = [
    get_realtime_data,
    get_historical_data,
    get_valuation_summary,
    get_financial_comparison,
    get_fund_flow_data,
    get_calculate_technical_indicators,
    get_market_sentiment,
    get_institutional_research,
    get_market_environment,
]
executor_llm = get_llm().bind_tools(tools)


def executor_agent(
    task: str, context: str, tool_history: List[str]
) -> Tuple[str, List[str]]:
    """
    执行单个任务的函数
    Returns: (execution_result_string, list_of_newly_used_tools)
    """
    print(f"\n⚙️ [Executor] 开始执行: {task}")

    # 构造 Prompt (Context 依然保留，因为 LLM 还需要看数据内容)
    messages = [
        SystemMessage(
            content=f"{EXECUTOR_SYSTEM_PROMPT}\n\n=== 历史执行记录 (Context) ===\n{context}"
        ),
        HumanMessage(content=task),
    ]

    response = executor_llm.invoke(messages)

    newly_used_tools = []  # 记录本次新调用的工具

    if response.tool_calls:
        results = []
        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]

            # 【核心优化：基于列表的精准去重】
            if tool_name in tool_history:
                print(
                    f"⏭️ [Executor] 🚫 列表查重拦截: {tool_name} (已在 tool_history 中)"
                )
                results.append(f"工具 {tool_name} 的数据已存在，跳过调用。")
                continue

            # 正常调用
            if tool_name in {t.name: t for t in tools}:
                selected_tool = {t.name: t for t in tools}[tool_name]
                print(f"🔧 [Executor] 调用工具: {tool_name}")
                tool_output = selected_tool.invoke(tool_call["args"])

                results.append(str(tool_output))

                print(f"✅ [Executor] 工具调用成功: {tool_name}")

                # 记录到新工具列表
                newly_used_tools.append(tool_name)
            else:
                print(f"❌ [Executor] 工具未找到: {tool_name}")

        return "\n".join(results), newly_used_tools
    else:
        print("⏭️ [Executor] 跳过工具调用")
        return response.content, newly_used_tools
