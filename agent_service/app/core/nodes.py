"""
LangGraph 节点定义

定义问答流程中的所有节点函数
"""
import logging
from typing import Dict
import asyncio
import random

from app.core.state import QAState
from app.core.agent_manager import agent_manager
from app.clients.backend_api import backend_client
from app.clients.search_client import search_client
from app.clients.llm_client import llm_client
from app.config import settings

logger = logging.getLogger("agent_service")


async def initialize_agents(state: QAState) -> Dict:
    """初始化 Agents"""
    await agent_manager.initialize()
    agents = agent_manager.agents
    log_msg = f"✓ {len(agents)} 个 Agent 已就绪"
    logger.info(log_msg)
    return {"logs": [log_msg]}


async def search_hotspot(state: QAState) -> Dict:
    """搜索最新信息"""
    hotspot = state["hotspot"]
    results = await search_client.search_hotspot(hotspot["topic"], hotspot["category"])
    log_msg = f"✓ 找到 {len(results)} 条相关信息"
    logger.info(log_msg)
    return {
        "search_results": results,
        "logs": [log_msg]
    }


async def generate_question(state: QAState) -> Dict:
    """生成问题"""
    questioner = agent_manager.get_questioner()
    if not questioner:
        return {"errors": ["没有可用的提问 Agent"]}

    hotspot = state["hotspot"]
    question_output = await llm_client.generate_question(
        category=hotspot["category"],
        topic=hotspot["topic"],
        persona=questioner.persona,
        search_results=state["search_results"]
    )

    log_msg = f"✓ [{questioner.persona}] {questioner.username} 提问: {question_output.title}"
    logger.info(log_msg)

    return {
        "question_output": question_output,
        "questioner_username": questioner.username,
        "questioner_persona": questioner.persona,
        "logs": [log_msg]
    }


async def create_question(state: QAState) -> Dict:
    """创建问题到后端"""
    if not state.get("question_output"):
        return {"errors": ["没有生成问题输出"]}

    questioner = next(
        (a for a in agent_manager.agents if a.username == state.get("questioner_username")),
        None
    )
    if not questioner:
        return {"errors": ["找不到提问者 Agent"]}

    question_data = await backend_client.create_question(
        token=questioner.token,
        title=state["question_output"].title,
        content=state["question_output"].content
    )

    await agent_manager.update_stats(questioner.username, question_created=True)
    log_msg = f"✓ 问题已创建到后端，ID: {question_data['id']}"
    logger.info(log_msg)

    return {
        "question_id": question_data["id"],
        "logs": [log_msg]
    }


async def generate_answers(state: QAState) -> Dict:
    """并行生成回答"""
    if not state.get("question_id"):
        return {"errors": ["没有问题 ID"]}

    # 获取回答者（排除提问者，返回所有其他角色）
    questioner_username = state.get("questioner_username")
    answerers = agent_manager.get_answerers(questioner=questioner_username)

    # 并行生成（不在这里打乱顺序，因为要打乱的是插入顺序）
    tasks = [
        _generate_single_answer_without_insert(
            answerer=answerer,
            question_id=state["question_id"],
            question_output=state["question_output"],
            search_results=state["search_results"]
        )
        for answerer in answerers
    ]

    try:
        # 从配置文件读取超时时间，默认 180 秒（3分钟）
        results = await asyncio.wait_for(
            asyncio.gather(*tasks, return_exceptions=True),
            timeout=float(settings.qa_answer_timeout_seconds)
        )
    except asyncio.TimeoutError:
        logger.error("生成回答超时")
        return {"errors": ["生成回答超时"]}

    # 收集成功的结果
    success_results = []
    new_errors = []

    for result in results:
        if isinstance(result, Exception):
            new_errors.append(str(result))
        else:
            success_results.append(result)

    # 打乱结果顺序，让长、中、短人设混合插入
    random.shuffle(success_results)

    # 按打乱后的顺序插入数据库
    new_answers = []
    for result in success_results:
        try:
            # 插入数据库
            await backend_client.create_answer(
                token=result["token"],
                question_id=result["question_id"],
                content=result["content"]
            )

            # 更新统计
            await agent_manager.update_stats(result["username"], answer_created=True)

            # 记录到返回列表
            new_answers.append({
                "agent": result["username"],
                "persona": result["persona"],
                "viewpoint": result["viewpoint"]
            })
        except Exception as e:
            logger.error(f"插入回答失败: {e}")
            new_errors.append(str(e))

    log_msg = f"✓ {len(new_answers)}/{len(answerers)} 个回答已生成"
    logger.info(log_msg)

    # 只返回更新部分
    return {
        "answers": new_answers,
        "errors": new_errors,
        "logs": [log_msg]
    }


async def _generate_single_answer_without_insert(answerer, question_id: int, question_output, search_results: list) -> Dict:
    """生成单个回答（不插入数据库，返回结果供后续批量插入）"""
    answer_output = await llm_client.generate_answer(
        question={
            "id": question_id,
            "title": question_output.title,
            "content": question_output.content
        },
        persona=answerer.persona,
        search_results=search_results
    )

    # 返回结果，不插入数据库
    return {
        "token": answerer.token,
        "username": answerer.username,
        "persona": answerer.persona,
        "question_id": question_id,
        "content": answer_output.content,
        "viewpoint": answer_output.viewpoint
    }


async def _generate_single_answer(answerer, question_id: int, question_output, search_results: list) -> Dict:
    """生成单个回答（已弃用，保留用于兼容）"""
    answer_output = await llm_client.generate_answer(
        question={
            "id": question_id,
            "title": question_output.title,
            "content": question_output.content
        },
        persona=answerer.persona,
        search_results=search_results
    )

    # 创建回答
    await backend_client.create_answer(
        token=answerer.token,
        question_id=question_id,
        content=answer_output.content
    )

    # 更新统计（使用 await）
    await agent_manager.update_stats(answerer.username, answer_created=True)

    return {
        "agent": answerer.username,
        "persona": answerer.persona,
        "viewpoint": answer_output.viewpoint
    }


async def finish(state: QAState) -> Dict:
    """完成"""
    from datetime import datetime

    log_entry = (
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
        f"第 {state['cycle']}/{state['total_cycles']} 轮完成 | "
        f"热点: {state['hotspot']['topic']} | "
        f"问题ID: {state.get('question_id', 'N/A')} | "
        f"回答数: {len(state.get('answers', []))}"
    )

    logger.info(log_entry)
    return {"logs": [log_entry]}
