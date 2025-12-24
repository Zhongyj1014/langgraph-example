from langgraph.graph import StateGraph, END
from agents.Industry.state import IndustryState
from agents.Industry.nodes import quant_screener_node, logic_validator_node

# 1. 初始化图
workflow = StateGraph(IndustryState)

# 2. 添加节点
workflow.add_node("quant_screener", quant_screener_node)
workflow.add_node("logic_validator", logic_validator_node)

# 3. 定义流程 (串行)
workflow.set_entry_point("quant_screener")
workflow.add_edge("quant_screener", "logic_validator")
workflow.add_edge("logic_validator", END)

# 4. 编译应用
industry_app = workflow.compile()

if __name__ == "__main__":
    from datetime import datetime

    print("🚀 启动 Industry Agent 全流程测试...")
    # 模拟输入 (注意：实际运行时 industry_news 会由 Macro Agent 传入)
    inputs = {
        "current_date": datetime.now().strftime("%Y-%m-%d"),
        "industry_news": [],  # 传空列表会让 logic_validator_node 自动去抓实时新闻
    }
    result = industry_app.invoke(inputs)

    print("\n\n##################################")
    print("🎉 Industry Agent 执行完毕")
    print("##################################")
    print("【精选板块】:", result.get("selected_industries"))
    print("\n【分析报告】:\n", result.get("industry_report"))
