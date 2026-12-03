"""最小对话智能体核心逻辑（零落盘凭据：支持调用时动态传入或读取云端容器环境变量）"""

import os
from typing import Annotated, List, Optional, TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages

DEFAULT_MODEL_NAME = "deepseek-v4.1-flash"
DEFAULT_MODEL_URL = "https://api.modelarts-maas.com/openai/v1"


def _clean_value(value: Optional[str]) -> str:
    if not value:
        return ""
    cleaned = value.strip()
    if cleaned.startswith("<") and cleaned.endswith(">"):
        cleaned = cleaned[1:-1].strip()
    return cleaned


class AgentState(TypedDict):
    """LangGraph 状态定义"""
    messages: Annotated[List[BaseMessage], add_messages]


class BasicAgent:
    """基础对话智能体（LangGraph + 华为云 MaaS / OpenAI 兼容接口）"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_url: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        # 优先使用调用方显式传入（仅存内存，不写文件），其次读取云端容器环境变量
        resolved_key = _clean_value(
            api_key
            or os.getenv("MODEL_API_KEY")
            or os.getenv("LLM_API_KEY")
            or os.getenv("OPENAI_API_KEY")
        )
        if not resolved_key:
            raise ValueError(
                "未提供模型 API Key！请在运行时交互输入，或在 AgentArts 控制台环境变量中配置 MODEL_API_KEY。"
            )

        self.model_url = _clean_value(
            model_url
            or os.getenv("MODEL_URL")
            or os.getenv("LLM_BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
            or DEFAULT_MODEL_URL
        )
        self.model_name = _clean_value(
            model_name
            or os.getenv("MODEL_NAME")
            or os.getenv("LLM_MODEL_ID")
            or os.getenv("OPENAI_MODEL_NAME")
            or DEFAULT_MODEL_NAME
        )

        self._llm = ChatOpenAI(
            model=self.model_name,
            base_url=self.model_url,
            api_key=resolved_key,
            temperature=0.7,
            timeout=20,
            max_retries=0,
        )
        self.system_prompt = "你是一个乐于助人的 AI 助手，请简明扼要地回答问题。"
        self.graph = self._build_graph()

    def _build_graph(self):
        """构建极简 LangGraph 状态图：agent 节点 -> END"""
        async def model_node(state: AgentState) -> AgentState:
            response = await self._llm.ainvoke(state["messages"])
            return {"messages": [response]}

        workflow = StateGraph(AgentState)
        workflow.add_node("agent", model_node)
        workflow.set_entry_point("agent")
        workflow.add_edge("agent", END)
        return workflow.compile()

    async def arun(self, user_input: str) -> str:
        """异步执行对话，避免阻塞 AgentArts /ping 健康检查"""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=user_input),
        ]
        result = await self.graph.ainvoke({"messages": messages})
        return str(result["messages"][-1].content)

    def run(self, user_input: str) -> str:
        """同步执行（供本地 main.py 交互测试使用）"""
        import asyncio
        return asyncio.run(self.arun(user_input))
