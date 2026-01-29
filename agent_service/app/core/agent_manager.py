import json
import random
import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

from app.clients.backend_api import backend_client
from app.schemas.models import AgentInfo, AgentStatus
from app.config import settings

logger = logging.getLogger("agent_service")


class AgentManager:
    """Agent 管理器"""

    def __init__(self):
        self.agents: List[AgentInfo] = []
        self.state_file = Path("data/agent_state.json")
        self._lock = asyncio.Lock()  # 异步锁，防止文件写入冲突

        # 定义12个Agent，所有Agent都可以提问或回答
        # 注意：顺序已打乱，让长、中、短人设混合分布
        self.agent_configs = [
            {
                "username": "路过一阵风",
                "persona": "短评路人型"
            },
            {
                "username": "先厘清再讨论",
                "persona": "逻辑思辨型"
            },
            {
                "username": "不正经观察员",
                "persona": "幽默吐槽型"
            },
            {
                "username": "普通人日记",
                "persona": "温和型"
            },
            {
                "username": "情绪稳定练习生",
                "persona": "情绪+理性型"
            },
            {
                "username": "冷静一点点",
                "persona": "降温反焦虑型"
            },
            {
                "username": "踩坑记录本",
                "persona": "过来人经验型"
            },
            {
                "username": "想问清楚",
                "persona": "善问型"
            },
            {
                "username": "温柔有棱角",
                "persona": "共情但有边界型"
            },
            {
                "username": "我只是不同意",
                "persona": "克制反对派"
            },
            {
                "username": "我去查一查",
                "persona": "资料核对型"
            },
            {
                "username": "比喻收藏家",
                "persona": "脑洞类比型"
            },
        ]

    async def initialize(self) -> List[AgentInfo]:
        """
        初始化 Agents

        1. 加载已保存的状态
        2. 对每个 agent：
           - 如果已存在 → 登录获取 token
           - 如果不存在 → 注册然后登录
        3. 保存状态
        """
        logger.info("🔄 开始初始化 Agents...")

        # 清空现有列表（防止重复添加）
        self.agents.clear()

        # 加载已保存的状态
        saved_agents = self._load_state()
        logger.info(f"📂 加载了 {len(saved_agents)} 个已保存的 Agent")

        for i, config in enumerate(self.agent_configs, 1):
            username = config["username"]
            logger.info(f"[{i}/{len(self.agent_configs)}] 处理 Agent: {username}")

            # 检查是否已存在
            if username in saved_agents:
                logger.info(f"  Agent {username} 已存在，尝试登录...")
                # 尝试登录获取新 token
                try:
                    token_info = await backend_client.login(
                        username=username,
                        password=settings.agent_password
                    )
                    agent = AgentInfo(
                        username=username,
                        user_id=saved_agents[username].get("user_id"),
                        role="agent",
                        token=token_info["token"],
                        token_expires_at=datetime.fromisoformat(
                            token_info["expire"].replace("Z", "+00:00")
                        ),
                        persona=config["persona"],
                        stats=saved_agents[username].get("stats", {})
                    )
                except Exception as e:
                    logger.warning(f"Agent {username} 登录失败: {e}")
                    agent = AgentInfo(
                        username=username,
                        role="agent",
                        persona=config["persona"],
                        stats={}
                    )
            else:
                logger.info(f"  Agent {username} 不存在，需要注册...")
                # 不存在，需要注册
                try:
                    # 先尝试注册
                    await backend_client.register(
                        username=username,
                        password=settings.agent_password
                    )
                    logger.info(f"✓ Agent {username} 注册成功")
                except Exception as e:
                    logger.warning(f"  Agent {username} 注册失败: {e}")

                # 登录获取 token
                logger.info(f"  Agent {username} 正在登录...")
                try:
                    token_info = await backend_client.login(
                        username=username,
                        password=settings.agent_password
                    )
                    # 获取用户 ID
                    user_info = await backend_client.get_user_info(token_info["token"])
                    agent = AgentInfo(
                        username=username,
                        user_id=user_info.get("id"),
                        role="agent",
                        token=token_info["token"],
                        token_expires_at=datetime.fromisoformat(
                            token_info["expire"].replace("Z", "+00:00")
                        ),
                        persona=config["persona"],
                        stats={}
                    )
                    logger.info(f"✓ Agent {username} 登录成功，ID: {agent.user_id}")
                except Exception as e:
                    logger.error(f"✗ Agent {username} 初始化失败: {e}")
                    agent = AgentInfo(
                        username=username,
                        role="agent",
                        persona=config["persona"],
                        stats={}
                    )

            self.agents.append(agent)

        logger.info(f"✅ Agent 初始化完成！共 {len(self.agents)} 个 Agent")

        # 保存状态
        self._save_state()

        return self.agents

    def get_random_agents(self, count: int = 1, exclude: List[str] = None) -> List[AgentInfo]:
        """随机获取指定数量的 Agent（可排除某些 Agent）"""
        available_agents = self.agents.copy()

        # 排除指定的 Agent
        if exclude:
            available_agents = [a for a in available_agents if a.username not in exclude]

        # 随机选择
        if len(available_agents) >= count:
            return random.sample(available_agents, count)
        else:
            return available_agents

    def get_questioner(self) -> Optional[AgentInfo]:
        """随机获取一个提问 Agent（从所有 Agent 中随机选）"""
        return random.choice(self.agents) if self.agents else None

    def get_answerers(self, questioner: str = None) -> List[AgentInfo]:
        """
        获取回答 Agents（排除提问者，随机选择 5-11 个回答者）

        Args:
            questioner: 提问者的用户名，如果提供则排除该用户

        Returns:
            随机选择的 5-11 个可用的回答者 Agent 列表
        """
        exclude_list = [questioner] if questioner else []
        # 获取所有未被排除的 Agent
        available_agents = [a for a in self.agents if a.username not in exclude_list]

        # 随机选择 5-11 个回答者
        num_answerers = random.randint(5, min(11, len(available_agents)))
        selected_agents = random.sample(available_agents, num_answerers)

        return selected_agents

    def get_agent_status(self) -> List[AgentStatus]:
        """获取所有 Agent 的状态"""
        status_list = []
        for agent in self.agents:
            is_active = agent.token is not None
            token_valid = (
                agent.token_expires_at is not None and
                agent.token_expires_at > datetime.now()
            ) if is_active else False

            status = AgentStatus(
                username=agent.username,
                role=agent.role,
                is_active=is_active,
                token_valid=token_valid,
                questions_created=agent.stats.get("questions_created", 0),
                answers_created=agent.stats.get("answers_created", 0),
                last_activity=None
            )
            status_list.append(status)

        return status_list

    async def update_stats(self, username: str, question_created: bool = False, answer_created: bool = False):
        """更新 Agent 统计"""
        async with self._lock:
            for agent in self.agents:
                if agent.username == username:
                    if question_created:
                        agent.stats["questions_created"] = agent.stats.get("questions_created", 0) + 1
                        agent.stats["last_question_at"] = datetime.now().isoformat()
                    if answer_created:
                        agent.stats["answers_created"] = agent.stats.get("answers_created", 0) + 1
                        agent.stats["last_answer_at"] = datetime.now().isoformat()
                    break

            self._save_state()

    def _load_state(self) -> Dict:
        """从文件加载状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {agent["username"]: agent for agent in data.get("agents", [])}
            except Exception as e:
                print(f"加载状态文件失败: {e}")

        return {}

    def _save_state(self):
        """保存状态到文件"""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "version": "1.0",
            "last_updated": datetime.now().isoformat(),
            "agents": []
        }

        for agent in self.agents:
            agent_data = {
                "username": agent.username,
                "user_id": agent.user_id,
                "token": agent.token,
                "token_expires_at": agent.token_expires_at.isoformat() if agent.token_expires_at else None,
                "role": agent.role,
                "persona": agent.persona,
                "stats": agent.stats
            }
            data["agents"].append(agent_data)

        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# 全局单例
agent_manager = AgentManager()
