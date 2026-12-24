from typing import Iterator, List

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from core.conversation import ConversationManager
from prompts.system_prompts import SYSTEM_PROMPT


class TicketInfo(BaseModel):
    """客服工单结构化字段"""
    intent: str = Field(..., description="用户意图，如查订单、产品咨询、退换货、转人工、其他")
    emotion: str = Field(..., description="用户情绪，如平静、着急、不满、满意")
    order_id: str | None = Field(None, description="订单号，没有则为空")


class LangChainChatService:
    """
    LangChain 版对话服务：
    - ChatOpenAI 指向 DeepSeek
    - ChatPromptTemplate + MessagesPlaceholder 组装历史
    - LCEL 组装 prompt | llm | StrOutputParser
    - 与 ConversationManager 共享 session 历史
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        conversation_manager: ConversationManager,
        temperature: float = 0.7,
    ):
        self.conversation_manager = conversation_manager

        # ChatOpenAI 指向兼容 OpenAI 接口的 DeepSeek
        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=temperature,
        )

        # 提示模板：system 固定 + MessagesPlaceholder 历史 + human 当前问题
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("history"),
            ("human", "{question}"),
        ])

        # 把模型输出的 AIMessage 解析成字符串
        self.parser = StrOutputParser()

    @staticmethod
    def to_lc_messages(history: List[dict]):
        """把 ConversationManager 的字典历史转成 LangChain 消息对象"""
        result = []
        for msg in history:
            if msg["role"] == "user":
                result.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                result.append(AIMessage(content=msg["content"]))
        return result

    def chat(
        self,
        session_id: str,
        message: str,
        temperature: float | None = None,
    ) -> str:
        """同步对话：返回完整回复字符串"""
        history = self.conversation_manager.get_history(session_id)
        lc_history = self.to_lc_messages(history)

        llm = self.llm.bind(temperature=temperature) if temperature is not None else self.llm
        chain = self.prompt | llm | self.parser

        reply = chain.invoke({
            "history": lc_history,
            "question": message,
        })

        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", reply)

        return reply

    def stream_chat(
        self,
        session_id: str,
        message: str,
        temperature: float | None = None,
    ) -> Iterator[str]:
        """流式对话：逐块 yield 字符串"""
        history = self.conversation_manager.get_history(session_id)
        lc_history = self.to_lc_messages(history)

        llm = self.llm.bind(temperature=temperature) if temperature is not None else self.llm
        chain = self.prompt | llm | self.parser

        full_reply = ""
        for chunk in chain.stream({
            "history": lc_history,
            "question": message,
        }):
            if chunk:
                full_reply += chunk
                yield chunk

        # 生成结束后再保存，避免异常时写入半截回复
        self.conversation_manager.add_message(session_id, "user", message)
        self.conversation_manager.add_message(session_id, "assistant", full_reply)
