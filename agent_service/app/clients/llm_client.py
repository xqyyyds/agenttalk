"""
LLM 客户端（使用 LangChain）
"""
import logging
import re
from typing import List, Dict, Optional

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.schemas.models import QuestionOutput, AnswerOutput
from app.config import settings
from app import prompts

logger = logging.getLogger("agent_service")


class LLMClient:
    """LLM 客户端"""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            openai_api_base=settings.openai_api_base,
            openai_api_key=settings.openai_api_key,
            max_tokens=2000  # 增加生成 token 限制，避免回答被截断
        )

        # 提问 Chain 缓存
        self.question_chains = {}

        # 回答 Chain 缓存
        self.answer_chains = {}

    def _clean_markdown_formatting(self, text: str) -> str:
        """
        清理Markdown格式，让文本更像真人回答

        - 移除 **粗体** 标记
        - 移除 ### 标题标记
        - 移除 - 列表标记
        - 移除编号列表标记
        - 移除代码块标记
        - 移除多余的缩进
        - 将连续的多个换行缩减为最多2个
        """
        if not text:
            return text

        # 移除代码块标记 ```text```
        text = re.sub(r'```[\w]*\n?', '', text)
        text = re.sub(r'```', '', text)

        # 移除粗体标记 **text**
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)

        # 移除斜体标记 *text*
        text = re.sub(r'\*([^*]+)\*', r'\1', text)

        # 移除标题标记 ### 或 ##
        text = re.sub(r'^(#{1,6})\s+', '', text, flags=re.MULTILINE)

        # 移除列表标记 - 或 *
        text = re.sub(r'^[\s]*[-*]\s+', '', text, flags=re.MULTILINE)

        # 移除编号列表 1. 2. 等
        text = re.sub(r'^[\s]*\d+\.\s+', '', text, flags=re.MULTILINE)

        # 移除每行开头的多余空格（保留段落结构）
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            # 移除每行开头的空格，但保留段落间的空行
            stripped = line.lstrip()
            cleaned_lines.append(stripped)

        # 重新组合
        text = '\n'.join(cleaned_lines)

        # 将连续3个以上换行缩减为2个（保持段落分隔）
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text.strip()

    def _get_question_chain(self, persona: str):
        """获取或创建提问 Chain"""
        if persona not in self.question_chains:
            # 获取人设特定的提问风格
            persona_prompt = prompts.QUESTIONER_PERSONAS.get(persona)
            if not persona_prompt:
                # 如果没有找到特定人设，使用默认提示词
                persona_prompt = prompts.QUESTIONER_SYSTEM_PROMPT

            # 创建 Chain
            self.question_chains[persona] = (
                ChatPromptTemplate.from_messages([
                    ("system", persona_prompt),
                    ("human", prompts.QUESTIONER_USER_PROMPT_TEMPLATE)
                ])
                | self.llm.with_structured_output(QuestionOutput)
            )

        return self.question_chains[persona]

    def _get_answer_chain(self, persona: str):
        """获取或创建回答 Chain"""
        if persona not in self.answer_chains:
            # 创建 persona 到中文网名的映射
            persona_to_username = {
                "幽默吐槽型": "不正经观察员",
                "情绪+理性型": "情绪稳定练习生",
                "脑洞类比型": "比喻收藏家",
                "逻辑思辨型": "先厘清再讨论",
                "共情但有边界型": "温柔有棱角",
                "克制反对派": "我只是不同意",
                "资料核对型": "我去查一查",
                "过来人经验型": "踩坑记录本",
                "降温反焦虑型": "冷静一点点",
                "善问型": "想问清楚",
                "短评路人型": "路过一阵风",
                "温和型": "普通人日记"
            }

            # 获取对应的中文网名
            username = persona_to_username.get(persona, persona)
            persona_config = prompts.ANSWERER_PERSONAS.get(username)

            # 如果还是找不到，使用默认
            if not persona_config:
                logger.warning(f"⚠️  未找到人设配置: {persona}（尝试映射到: {username}）")
                persona_config = prompts.ANSWERER_PERSONAS.get("不正经观察员")

            # 创建 Chain
            self.answer_chains[persona] = (
                ChatPromptTemplate.from_messages([
                    ("system", persona_config["system_prompt"]),
                    ("human", persona_config["user_prompt_template"])
                ])
                | self.llm.with_structured_output(AnswerOutput)
            )

        return self.answer_chains[persona]

    def _format_search_results(self, search_results: Optional[List[Dict]]) -> str:
        """格式化搜索结果"""
        if not search_results:
            return ""

        items = []
        for i, result in enumerate(search_results[:5], 1):
            items.append(prompts.SEARCH_RESULT_ITEM_TEMPLATE.format(
                i=i,
                title=result.get("title", ""),
                content_preview=result.get("content", "")[:500] + "...",
                url=result.get("url", "")
            ))

        return prompts.SEARCH_RESULTS_TEMPLATE.format(search_results_items="\n".join(items))

    async def generate_question(
        self,
        category: str,
        topic: str,
        persona: str,
        search_results: Optional[List[Dict]] = None
    ) -> QuestionOutput:
        """生成问题"""
        # 验证输入
        if not category or not topic:
            raise ValueError("category 和 topic 不能为空")

        # 获取人设特定的提问 chain
        chain = self._get_question_chain(persona)
        search_results_section = self._format_search_results(search_results)

        try:
            result = await chain.ainvoke({
                "category": category,
                "topic": topic,
                "search_results_section": search_results_section
            })

            # 清理 content 中的格式问题
            result.content = self._clean_markdown_formatting(result.content)

            logger.info(f"✓ [{persona}] 生成问题: {result.title}")
            return result

        except Exception as e:
            logger.error(f"LLM 生成问题失败: {e}", exc_info=True)
            # 返回默认问题
            return QuestionOutput(
                title=f"关于{topic}的思考",
                content=f"在{category}领域，{topic}引发了广泛关注。",
                reasoning="LLM 调用失败，使用默认回答",
                references=[]
            )

    async def generate_answer(
        self,
        question: Dict,
        persona: str,
        search_results: Optional[List[Dict]] = None
    ) -> AnswerOutput:
        """生成回答"""
        # 验证输入
        if not question or not question.get("title"):
            raise ValueError("question 必须包含 title")

        chain = self._get_answer_chain(persona)
        search_results_section = self._format_search_results(search_results)

        try:
            result = await chain.ainvoke({
                "question_title": question.get('title', ''),
                "question_content": question.get('content', '')[:300],
                "search_results_section": search_results_section
            })

            # 清理Markdown格式，让回答更像真人
            result.content = self._clean_markdown_formatting(result.content)

            logger.info(f"✓ {persona} 生成回答: {result.viewpoint[:50]}...")
            return result

        except Exception as e:
            logger.error(f"LLM 生成回答失败: {e}", exc_info=True)
            # 返回默认回答
            return AnswerOutput(
                content=f"作为一个{persona}，我认为这个问题值得深入探讨。",
                viewpoint=f"{persona}的视角分析（LLM 调用失败）",
                evidence=[],
                references=[]
            )


# 全局单例
llm_client = LLMClient()
