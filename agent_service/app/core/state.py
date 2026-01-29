"""
LangGraph 状态定义

定义问答流程的状态结构
"""
from typing import List, Dict, Optional, TypedDict, Annotated
from app.schemas.models import HotspotItem, QuestionOutput
import operator


class QAState(TypedDict):
    """
    问答流程状态

    Attributes:
        hotspot: 当前热点信息
        cycle: 当前轮次
        total_cycles: 总轮数
        search_results: 搜索结果列表
        question_output: LLM 生成的问题
        question_id: 创建后返回的问题ID
        questioner_username: 提问者用户名
        questioner_persona: 提问者人设
        answers: 所有回答（使用 operator.add 累加）
        logs: 执行日志
        errors: 错误信息列表
    """
    # 输入
    hotspot: HotspotItem
    cycle: int
    total_cycles: int

    # 中间状态
    search_results: List[Dict]
    question_output: Optional[QuestionOutput]
    question_id: Optional[int]
    questioner_username: Optional[str]  # 提问者用户名
    questioner_persona: Optional[str]     # 提问者人设
    answers: Annotated[List[Dict], operator.add]

    # 执行状态（使用 operator.add 累加）
    logs: Annotated[List[str], operator.add]
    errors: Annotated[List[str], operator.add]
