from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_anthropic import ChatAnthropic

from dotenv import load_dotenv
load_dotenv()

# 상태 커스터 마이징
class ExtendedState(TypedDict):
    messages: Annotated[list, add_messages]
    classification: str   # 분류
    step: int             # 단계

llm = ChatAnthropic(model="claude-sonnet-5-5")

# 분류 함수
def classify(state: ExtendedState):
    # [2026-11-30 수정] 최신 모델은 thinking 블록 때문에 content가 리스트로 올 수 있어 .content 대신 .text를 사용한다 (아래 respond의 프롬프트도 동일)
    user_msg = state["messages"][-1].text
    res = llm.invoke(f"""
    질문을 다음 중 하나로 분류한다:
    tech / business / general
    질문: {user_msg}
    """)

    return {
        # [2026-11-30 수정] 최신 모델은 thinking 블록 때문에 content가 리스트로 올 수 있어 .content 대신 .text를 사용한다
        "classification": res.text.strip(),
        "step": state.get("step", 0) + 1
    }

# 응답 함수
def respond(state: ExtendedState):
    category = state["classification"]
    res = llm.invoke(f"""
    너는 {category} 전문가야.
    질문에 전문지식을 활용해서 답을 해야돼:
    {state["messages"][-1].text}
    """)

    return {
        "messages": [res],
        "step": state["step"] + 1
    }

# 그래프
work_flow = StateGraph(ExtendedState)

work_flow.add_node("classify", classify)
work_flow.add_node("respond", respond)

work_flow.add_edge(START, "classify")
work_flow.add_edge("classify", "respond")
work_flow.add_edge("respond", END)

graph = work_flow.compile()

# 실행
result = graph.invoke({
    "messages": [("user", "LangGraph가 뭐야?")]
})

print("분류:", result["classification"])
print("단계:", result["step"])
# [2026-11-30 수정] 최신 모델은 thinking 블록 때문에 content가 리스트로 올 수 있어 .content 대신 .text를 사용한다
print("응답:", result["messages"][-1].text[:200])
