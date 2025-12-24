from langgraph.graph import StateGraph, END
from agents.macro.state import MacroState
from agents.macro.nodes import (
    policy_analyst_node,
    market_analyst_node,
    economy_analyst_node,
    macro_strategist_node,
)
from datetime import datetime, timedelta

# 1. 初始化图
workflow = StateGraph(MacroState)

# 2. 添加节点
workflow.add_node("policy_analyst", policy_analyst_node)
workflow.add_node("market_analyst", market_analyst_node)
workflow.add_node("economy_analyst", economy_analyst_node)
workflow.add_node("macro_strategist", macro_strategist_node)

# 3. 定义流程 (顺序执行)
# Start -> Policy -> Market -> Economy -> Strategist -> End
workflow.set_entry_point("policy_analyst")

workflow.add_edge("policy_analyst", "market_analyst")
workflow.add_edge("market_analyst", "economy_analyst")
workflow.add_edge("economy_analyst", "macro_strategist")
workflow.add_edge("macro_strategist", END)

# 4. 编译应用
macro_app = workflow.compile()

if __name__ == "__main__":
    print("🚀 启动 Macro Agent 全流程测试...")
    result = macro_app.invoke({"current_date": datetime.now().strftime("%Y-%m-%d")})
    print("\n\n##################################")
    print("🎉 全流程执行完毕，最终结果：")
    print("##################################")
    print(result.get("final_report"))
