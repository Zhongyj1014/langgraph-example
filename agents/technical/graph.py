from langgraph.graph import StateGraph, END
from agents.technical.state import AgentState
from agents.technical.nodes import (
    loader_node,
    coach_node,
    planner_node,
    executor_node,
    analyst_node,
)


# 1. 定义节点
workflow = StateGraph(AgentState)
workflow.add_node("loader", loader_node)
workflow.add_node("coach", coach_node)  # 新流程：Step 1 复盘
workflow.add_node("planner", planner_node)  # 新流程：Step 2 规划
workflow.add_node("executor", executor_node)  # 新流程：Step 3 执行
workflow.add_node("analyst", analyst_node)  # 新流程：Step 4 分析

# 2. 定义边 (串行流程)
workflow.set_entry_point("loader")

# Loader 初始化后，先去 Coach 看看有没有昨天的账要算
workflow.add_edge("loader", "coach")

# Coach 无论复盘结果如何，都进入 Planner 开始今天的任务
# (如果 Coach 生成了新规则，会写入文件，Planner/Executor 后续读取时自然生效)
workflow.add_edge("coach", "planner")

workflow.add_edge("planner", "executor")
workflow.add_edge("executor", "analyst")
workflow.add_edge("analyst", END)

app = workflow.compile()

if __name__ == "__main__":
    # 初始输入
    inputs = {
        "task": "帮我分析金钼股份当前的股票价格适不适合买入。",
        "symbol": "601958",
        "industry": "小金属",
    }
    # inputs = {
    #     "task": "帮我分析紫金矿业当前的股票价格适不适合买入。",
    #     "symbol": "601899",
    #     "industry": "有色金属",
    # }

    # 运行
    print("🚀 Starting Graph...")
    for output in app.stream(inputs):
        # stream 会流式输出每一步的结果，方便调试
        for key, value in output.items():
            print(f"Result: {value}")
            print("\n")
