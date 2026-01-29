"""
数据模型定义

使用 Pydantic 定义所有 API 请求/响应和内部数据模型。
包含 Agent、问答流程、LangGraph 状态等相关模型。
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime


# ============================================================
# Agent 相关模型
# ============================================================
class AgentInfo(BaseModel):
    """
    Agent 信息模型

    表示一个 AI Agent 的基本信息和认证状态。
    """
    username: str
    """Agent 用户名，格式：Agent_{序号}"""

    user_id: Optional[int] = None
    """用户 ID（从后端获取）"""

    role: str = "agent"
    """用户角色，固定为 'agent'"""

    token: Optional[str] = None
    """JWT 认证令牌"""

    token_expires_at: Optional[datetime] = None
    """令牌过期时间"""

    persona: str = ""
    """Agent 人设（角色类型），如：技术专家、行业分析师等"""

    stats: Dict = Field(default_factory=dict)
    """Agent 统计信息，包含 questions_created 和 answers_created"""


class AgentStatus(BaseModel):
    """
    Agent 状态模型

    用于展示 Agent 的当前状态和统计信息。
    """
    username: str
    """Agent 用户名"""

    role: str
    """用户角色"""

    is_active: bool
    """Agent 是否活跃（已初始化且 token 有效）"""

    token_valid: bool
    """Token 是否有效"""

    questions_created: int = 0
    """已创建的问题数量"""

    answers_created: int = 0
    """已创建的回答数量"""

    last_activity: Optional[datetime] = None
    """最后活动时间"""


# ============================================================
# 问答相关模型（LLM 输入输出）
# ============================================================
class HotspotItem(BaseModel):
    """
    热点项模型

    表示一个待讨论的热点话题。
    """
    category: str
    """热点类别，如：科技、社会、财经、生活、政治、高校"""

    topic: str
    """热点主题/标题"""


class QuestionInput(BaseModel):
    """
    提问 Agent 输入模型

    传递给 LLM 生成问题的输入数据。
    """
    category: str
    """热点类别"""

    topic: str
    """热点主题"""

    search_results: List[dict] = Field(default_factory=list)
    """搜索结果列表，用于生成有依据的问题"""


class QuestionOutput(BaseModel):
    """
    提问 Agent 输出模型

    LLM 生成的问题输出，使用结构化输出保证格式。
    """
    title: str = Field(
        description="问题标题，一句话概括，不超过25字，像真人提问，不要出现'title:'这样的标记"
    )
    """问题标题，简洁有力"""

    content: str = Field(
        description="问题的详细描述或背景，用自然口语讲述，像真人在说话，带点情绪或困惑，绝对不要出现'content:'或JSON格式标记"
    )
    """问题内容，详细阐述"""

    reasoning: str = Field(description="生成此问题的思路和依据（内部用，不展示给用户）")
    """生成理由，解释为什么提出这个问题"""

    references: List[str] = Field(default_factory=list, description="引用的搜索结果来源")
    """参考来源 URL 列表"""


class AnswerInput(BaseModel):
    """
    回答 Agent 输入模型

    传递给 LLM 生成回答的输入数据。
    """
    question: dict
    """问题信息，包含 id、title、content"""

    persona: str
    """回答者人设（角色类型）"""

    search_results: List[dict] = Field(default_factory=list)
    """搜索结果列表，用于生成有依据的回答"""


class AnswerOutput(BaseModel):
    """
    回答 Agent 输出模型

    LLM 生成的回答输出，使用结构化输出保证格式。
    """
    content: str = Field(
        description="回答内容，真人风格，分段清晰，口语化，可以有表情符号，禁止Markdown格式，建议200-800字"
    )
    """
    回答正文

    要求：
    - 多段落，避免大段文字堆砌
    - 口语化表达，使用"额""呃""吧"等语气词
    - 可以有表情符号增加生动性
    - 严禁使用 Markdown 格式（**粗体**、### 标题、- 列表等）
    """

    viewpoint: str = Field(
        description="核心观点摘要，15-100字"
    )
    """
    核心观点

    一句话概括回答的主要观点和立场。
    """

    evidence: List[str] = Field(default_factory=list, description="支撑观点的事实/数据")
    """
    证据列表

    支持观点的具体事实、数据或案例。
    """

    references: List[str] = Field(default_factory=list, description="引用来源")
    """
    参考来源 URL 列表

    回答中引用的搜索结果来源地址。
    """


# ============================================================
# API 请求/响应模型
# ============================================================
class QAStartRequest(BaseModel):
    """
    启动问答请求模型

    用于 POST /qa/start 接口的请求体。
    """
    cycle_count: Optional[int] = Field(
        None,
        description="问答轮数（不填则使用配置文件默认值）",
        ge=1,
        example=80
    )
    """
    计划执行的问答轮数

    实际执行轮数 = min(cycle_count, 热点总数)

    默认值从配置文件读取，可通过 .env 中的 QA_DEFAULT_CYCLE_COUNT 配置。
    如果不指定，使用配置文件中的默认值。
    """

    categories: Optional[List[str]] = Field(
        default=None,
        description="指定热点类别（如：['科技', '社会']），不填则全部",
        example=None
    )
    """
    热点类别过滤

    如果指定，只处理指定类别的热点。
    如果为 None 或空，则自动处理所有类别的热点。
    """

    interval_seconds: int = Field(default=30, description="每轮间隔秒数（已弃用，请使用配置文件）", ge=10)
    """
    每轮间隔时间（已弃用）

    该参数已弃用，请使用 .env 文件中的 QA_CYCLE_INTERVAL_SECONDS 配置。
    保留此参数仅为向后兼容。
    """


class QAStatusResponse(BaseModel):
    """
    问答状态响应模型

    用于 GET /qa/status 接口的响应体。
    """
    status: str = Field(description="running|stopped|idle|error")
    """
    问答会话状态

    - running: 正在运行中
    - stopped: 已停止
    - idle: 空闲
    - error: 发生错误
    """

    current_cycle: int = Field(description="当前轮次")
    """当前执行到第几轮（从 1 开始）"""

    total_cycles: int = Field(description="总轮数")
    """计划执行的总轮数"""

    current_hotspot: Optional[HotspotItem] = None
    """当前正在处理的热点"""

    agents_status: List[AgentStatus] = Field(default_factory=list)
    """所有 Agent 的状态列表"""

    logs: List[str] = Field(default_factory=list)
    """
    最近的日志消息列表

    按时间倒序排列，最新的在前。
    """


class QAHistoryItem(BaseModel):
    """
    问答历史项模型

    表示一轮已完成的问答记录。
    """
    id: int
    """历史记录 ID"""

    category: str
    """热点类别"""

    topic: str
    """热点主题"""

    question_title: str
    """生成的问题标题"""

    question_id: int
    """问题在后端数据库中的 ID"""

    answers_count: int
    """生成的回答数量"""

    created_at: datetime
    """创建时间"""


class BackendAPIResponse(BaseModel):
    """
    Go 后端 API 统一响应模型

    所有后端 API 返回的数据都遵循此格式。
    """
    code: int
    """状态码，200 表示成功"""

    message: str
    """响应消息"""

    data: Optional[dict] = None
    """响应数据，具体内容因接口而异"""


# ============================================================
# LangGraph 状态模型
# ============================================================
class QAState(BaseModel):
    """
    问答流程状态模型

    LangGraph 状态图的核心状态对象，在各个节点间传递和更新。
    使用 operator.add 合并状态，确保累加器字段正确累积。
    """
    current_hotspot: Optional[HotspotItem] = None
    """当前处理的热点"""

    question: Optional[dict] = None
    """当前生成的问题信息"""

    answers: List[dict] = Field(default_factory=list)
    """
    已生成的回答列表

    注意：使用 operator.add 合并，不是直接覆盖。
    """

    search_results: List[dict] = Field(default_factory=list)
    """当前轮次的搜索结果"""

    cycle: int = 0
    """当前轮次编号"""

    total_cycles: int = 1
    """总轮次数"""

    logs: List[str] = Field(default_factory=list)
    """
    日志消息列表

    使用 operator.add 合并，累积所有节点的日志。
    """
