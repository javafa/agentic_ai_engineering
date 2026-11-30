from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition

from dotenv import load_dotenv
load_dotenv()

# 상태 정의
class State(TypedDict):
    messages: Annotated[list, add_messages]

@tool
def add(a: int, b: int) -> int:
    """두 수를 더합니다."""
    return a + b

tools = [add]

# [2026-11-30 수정] Sonnet 5.5는 thinking={"type": "disabled"}를 지원하지 않아 "between_tools"로 변경 (thinking 끔)
llm = ChatAnthropic(model="claude-sonnet-5-5", streaming=True,
                    thinking={"type": "between_tools"}).bind_tools(tools)

def agent(state: State):
    return {"messages": [llm.invoke(state["messages"])]}

work_flow = StateGraph(State)

work_flow.add_node("agent", agent)
work_flow.add_node("tools", ToolNode(tools))

work_flow.add_edge(START, "agent")
work_flow.add_conditional_edges("agent", tools_condition)
work_flow.add_edge("tools", "agent")

graph = work_flow.compile()

for event in graph.stream(
    {"messages": [("user", "3 + 5 계산해줘")]},
    stream_mode="values"
):
    print("EVENT:", event)
