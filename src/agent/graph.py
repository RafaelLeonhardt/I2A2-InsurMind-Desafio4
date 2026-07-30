"""LangGraph agent wiring: a prebuilt ReAct loop over the warehouse tools."""
from __future__ import annotations

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from src.agent.prompts import SYSTEM_PROMPT
from src.agent.tools import build_tools
from src.config import get_settings
from src.data.store import DuckDBStore


def build_agent(store: DuckDBStore, figures: list):
    settings = get_settings()
    model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)
    tools = build_tools(store, figures)
    return create_react_agent(model, tools, prompt=SYSTEM_PROMPT)


def ask(store: DuckDBStore, question: str) -> tuple[str, list]:
    """Runs one question through the agent. Returns (answer_text, figures)."""
    figures: list = []
    agent = build_agent(store, figures)
    result = agent.invoke({"messages": [("user", question)]})
    answer = result["messages"][-1].content
    return answer, figures
