"""
LangGraph 问答编排器
"""
import logging
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import asyncio
import json

from langgraph.graph import StateGraph, END

from app.core.state import QAState
from app.core import nodes
from app.core.agent_manager import agent_manager
from app.core.hotspots import hotspots_loader
from app.schemas.models import HotspotItem
from app.config import settings

logger = logging.getLogger("agent_service")


class LangGraphQAOrchestrator:
    """LangGraph 问答编排器"""

    def __init__(self):
        self.is_running = False
        self.history = []
        self.current_cycle = 0
        self.total_cycles = 0
        self.graph = self._build_graph()
        # 已处理热点记录文件
        self.processed_hotspots_file = Path(settings.logs_dir) / "processed_hotspots.json"
        self.processed_hotspots = self._load_processed_hotspots()

    def _load_processed_hotspots(self) -> set:
        """加载已处理的热点记录"""
        if not self.processed_hotspots_file.exists():
            return set()

        try:
            with open(self.processed_hotspots_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data.get("hotspots", []))
        except Exception as e:
            logger.warning(f"加载已处理热点记录失败: {e}")
            return set()

    def _save_processed_hotspot(self, hotspot_topic: str):
        """保存已处理的热点"""
        self.processed_hotspots.add(hotspot_topic)

        try:
            # 确保 logs 目录存在
            self.processed_hotspots_file.parent.mkdir(parents=True, exist_ok=True)

            with open(self.processed_hotspots_file, "w", encoding="utf-8") as f:
                json.dump({
                    "hotspots": list(self.processed_hotspots),
                    "updated_at": datetime.now().isoformat()
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存已处理热点记录失败: {e}")

    def _build_graph(self):
        """构建 LangGraph StateGraph"""
        graph = StateGraph(QAState)

        # 添加节点（移除 initialize_agents，只在会话开始时初始化一次）
        graph.add_node("search_hotspot", nodes.search_hotspot)
        graph.add_node("generate_question", nodes.generate_question)
        graph.add_node("create_question", nodes.create_question)
        graph.add_node("generate_answers", nodes.generate_answers)
        graph.add_node("finish", nodes.finish)

        # 添加边（线性流程）
        graph.set_entry_point("search_hotspot")
        graph.add_edge("search_hotspot", "generate_question")
        graph.add_edge("generate_question", "create_question")
        graph.add_edge("create_question", "generate_answers")
        graph.add_edge("generate_answers", "finish")
        graph.add_edge("finish", END)

        logger.info("✓ LangGraph 构建完成")
        return graph.compile()

    async def start_qa_session(
        self,
        cycle_count: int = 1,
        categories: Optional[List[str]] = None
    ):
        """启动问答会话"""
        if self.is_running:
            logger.warning("⚠️ 问答会话已在运行中")
            return

        self.is_running = True
        self.current_cycle = 0
        self.total_cycles = cycle_count

        # 加载热点
        hotspots_loader.load()

        # 智能处理 categories 参数
        # 如果 categories 为 None 或空列表，自动提取所有类别
        if not categories:
            # 从热点文件中提取所有类别
            all_categories = hotspots_loader.get_categories()
            logger.info(f"未指定类别，自动提取所有类别: {all_categories}")
            categories = all_categories

        # 过滤掉无效值：["string"]等占位符
        valid_categories = [c for c in categories if c and c != "string" and len(c.strip()) > 0]

        if valid_categories:
            logger.info(f"调用 _get_filtered_hotspots({valid_categories})")
            hotspots = self._get_filtered_hotspots(valid_categories)
        else:
            logger.info("categories 中无有效类别，使用全部热点")
            hotspots = hotspots_loader.shuffle_hotspots()

        # 过滤已处理的热点
        original_count = len(hotspots)
        hotspots = [h for h in hotspots if h['topic'] not in self.processed_hotspots]
        filtered_count = original_count - len(hotspots)

        if filtered_count > 0:
            logger.info(f"🔍 已过滤 {filtered_count} 个已处理的热点")

        if not hotspots:
            logger.warning("⚠️ 没有新的热点需要处理")
            self.is_running = False
            return

        logger.info(f"🚀 启动问答会话，计划 {cycle_count} 轮，可用 {len(hotspots)} 个新热点")

        # 在循环外部显式初始化一次 Agents（避免每轮都重复登录）
        logger.info("🔄 正在初始化 Agents...")
        await agent_manager.initialize()

        # 执行问答循环
        try:
            for i in range(min(cycle_count, len(hotspots))):
                self.current_cycle = i + 1  # 更新当前轮次
                # 初始化状态
                initial_state: QAState = {
                    "hotspot": hotspots[i],
                    "cycle": i + 1,
                    "total_cycles": cycle_count,
                    "search_results": [],
                    "question_output": None,
                    "question_id": None,
                    "questioner_username": None,
                    "questioner_persona": None,
                    "answers": [],
                    "logs": [],
                    "errors": []
                }

                logger.info(f"\n第 {i + 1}/{cycle_count} 轮: {hotspots[i]['topic']}")

                # 执行图
                final_state = await self.graph.ainvoke(initial_state)

                # 记录历史
                self.history.append({
                    "id": len(self.history) + 1,
                    "cycle": i + 1,
                    "hotspot": hotspots[i],
                    "question_id": final_state.get("question_id"),
                    "answers_count": len(final_state["answers"]),
                    "created_at": datetime.now()
                })

                # 标记热点为已处理
                self._save_processed_hotspot(hotspots[i]['topic'])

                # 间隔
                if i < cycle_count - 1:
                    await asyncio.sleep(settings.qa_cycle_interval_seconds)

            logger.info(f"✅ 问答会话完成！共处理 {min(cycle_count, len(hotspots))} 个热点")

        except Exception as e:
            logger.error(f"❌ 问答会话出错: {e}", exc_info=True)
            raise

        finally:
            self.is_running = False

    def _get_filtered_hotspots(self, categories: List[str]) -> List[HotspotItem]:
        """获取指定类别的热点"""
        filtered = []
        for category in categories:
            filtered.extend(hotspots_loader.get_hotspots_by_category(category))
        return filtered

    def get_status(self) -> Dict:
        """获取当前状态"""
        return {
            "status": "running" if self.is_running else "idle",
            "current_cycle": self.current_cycle,
            "total_cycles": self.total_cycles,
            "history_count": len(self.history),
            "history": self.history[-50:],
            "logs": []
        }

    def stop(self):
        """停止问答会话"""
        self.is_running = False
        logger.info("⏹️ 问答会话已停止")


# 全局单例
qa_orchestrator = LangGraphQAOrchestrator()
