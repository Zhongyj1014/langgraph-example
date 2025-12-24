from typing import TypedDict, List, Optional, Dict, Any
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    """
    全流程状态定义
    """

    # --- 1. 输入与任务 ---
    task: str  # 用户的原始指令 (如 "分析 601899")
    symbol: Optional[str]
    industry: Optional[str]
    # --- 2. 规划层 ---
    plan: List[str]  # Planner 生成的任务清单
    current_step_index: int  # 当前执行到第几步了

    # --- 3. 执行层 (短期记忆) ---
    # 存储执行过程中的中间产物
    market_data: Dict[str, Any]  # 查到的所有数据 (K线、财务等)
    execution_logs: List[str]  # 每一歩执行的简要日志
    tool_history: List[str]

    # --- 4. 产出层 ---
    final_report: Optional[str]  # Executor 生成的最终分析报告
    trading_decision: Optional[str]  # 最终决策 (BUY/SELL/HOLD)
    current_price: Optional[float]  # 当前分析时的价格

    # --- 5. 进化层 (长期记忆接口) ---
    # 这些是从外部文件/数据库加载进来的，作为 Context 传给 LLM
    planner_rules: str  # Planner 的历史教训
    executor_rules: str  # Executor 的分析法则

    # --- 6. 反馈层 ---
    coach_feedback: Optional[dict]  # Coach 的判责结果
    retry_count: int  # 重试次数 (防止死循环)

    # --- 7. LangChain 兼容性 ---
    # 如果你想用 LangChain 的标准 Tool调用，保留这个字段很有用
    messages: List[BaseMessage]

    # --- 8. 复盘层 ---
    last_analysis_data: Dict[str, Any]  # 上一次分析结果
    review_status: str  # "PENDING" (待复盘), "DONE" (复盘完/无记录), "SKIP" (跳过)
    actual_outcome: Optional[str]  # 今天的行情结果 (复盘用)
