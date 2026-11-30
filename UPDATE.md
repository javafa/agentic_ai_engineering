# 업데이트 내역

책 출간 이후 바뀐 내용을 날짜별로 정리합니다. 코드 안에서도 같은 날짜의 주석(`# [YYYY-MM-DD 수정] ...`)으로 바뀐 위치와 이유를 확인할 수 있습니다.

---

## 2026-11-30 · Claude 모델 업데이트 (Sonnet 5.5 / Haiku 5.5)

예제에서 사용하던 Claude 모델을 최신 버전으로 바꿨습니다. 책의 코드 구조는 그대로 두고, 새 모델에서 오류가 나거나 동작이 달라지는 부분만 최소한으로 고쳤습니다.

### 1. 모델 변경

| 기존 모델 | 변경 모델 | 대상 |
|---|---|---|
| `claude-sonnet-5` | `claude-sonnet-5-5` | 3장 `langgraph_react.py`, 7장 전체, 8장 `handoff.py`·`handoff_resolved.py`·`supervisor.py`, 10·11장 `config.py` |
| `claude-sonnet-4-5` | `claude-haiku-5-5` | 2~6장 (비용과 설명 편의를 위해 쓰던 4.x 모델을 최신 Haiku로 변경) |
| `claude-haiku-4-5` | `claude-haiku-5-5` | 8장 `hierarchical.py`, 9장 `main.py` |

13장은 vLLM으로 서빙하는 오픈소스 모델(Qwen, Llama)을 쓰므로 바뀌지 않았습니다.

### 2. 코드가 바뀐 부분

새 모델은 다음 네 가지가 이전 모델과 다릅니다.

- **thinking이 기본으로 켜져 있습니다.** 응답 맨 앞에 `thinking` 블록이 올 수 있어서, 첫 번째 블록을 답변으로 읽던 코드가 깨집니다.
- **툴 강제 호출이 막혔습니다 (Sonnet 5.5).** `tool_choice`를 `any`나 특정 툴로 지정하면 400 오류가 납니다.
- **`thinking={"type": "disabled"}`가 막혔습니다 (Sonnet 5.5).** thinking을 끄려면 `"between_tools"`를 씁니다.
- **assistant prefill이 막혔습니다.** 메시지 목록을 assistant 메시지로 끝내 응답을 미리 채우면 400 오류가 납니다.

| 바뀐 내용 | 이유 | 파일 |
|---|---|---|
| `response.content[0].text` → `"".join(b.text for b in response.content if b.type == "text")` | 응답 앞에 thinking 블록이 올 수 있어 text 블록만 모음 | 2장 `weather.py`, 4장 `basic_memory.py`·`entity_memory.py`·`hybrid_memory.py`·`sliding_window.py`·`summary_memory.py`, 5장 `cost_guard.py` |
| LangChain 메시지의 `.content` → `.text` | thinking 블록 때문에 `content`가 문자열이 아닌 리스트로 올 수 있음 | 4장 `checkpointer_basic.py`·`checkpointer_sqlite.py`·`multi_user_service.py`, 5장 `pydantic_output.py`, 6장 `agentic_rag.py`·`graph_rag.py`·`graph_rag_community.py`·`naive_rag.py`·`query_rewrite.py`, 7장 `extended_state.py`·`human_approval.py`·`tool_graph.py`, 8장 `hierarchical.py` |
| `thinking={"type": "disabled"}` → `thinking={"type": "between_tools"}` | Sonnet 5.5는 `disabled`를 지원하지 않음 (`between_tools`도 thinking을 끈 상태) | 7장 `streaming_basic.py`·`streaming_tool.py` |
| `bind_tools(tools, tool_choice="any")` → `bind_tools(tools)` | Sonnet 5.5는 툴 강제 호출을 지원하지 않음 | 7장 `human_approval.py` |
| 사용자 요청에 수신자·일정 명시 | 강제 호출 없이도 모델이 바로 `send_email`을 호출해 승인 단계로 넘어가도록 함 | 7장 `human_approval.py` |
| `with_structured_output(X)` → `with_structured_output(X, method="json_schema")` | Sonnet 5.5는 툴 강제 호출을 지원하지 않아, Claude의 구조화된 출력 기능을 사용 | 8장 `handoff.py`·`handoff_resolved.py`·`supervisor.py`, 10장 `nodes.py`, 11장 `planner.py`·`perception.py` |
| assistant `"{"` prefill 제거, 응답을 그대로 JSON으로 변환 | Haiku 5.5는 prefill을 지원하지 않음 (시스템 프롬프트의 "JSON만 출력" 지시로 충분) | 4장 `entity_memory.py` |
| ReAct 시스템 프롬프트에 "Action은 텍스트로 쓰지 말고 실제 Tool 호출로 실행합니다" 추가 | Haiku 5.5가 `Action: get_weather(...)`를 글자로만 쓰고 툴을 호출하지 않는 경우가 있음 | 3장 `react_agent.py` |
| 가격 상수를 Haiku 5.5 기준($0.10 / $0.50)으로 변경 | 모델 변경에 따라 비용 계산을 맞춤 | 5장 `cost_guard.py` |
| 비용 계산의 `/ 200_000` → `/ 1_000_000` | 가격이 1M 토큰당 기준이라 기존 코드는 비용을 5배로 계산하던 버그 수정 | 5장 `cost_guard.py` |
| 출력 예시 주석 `31` → `33` | 새 토크나이저는 같은 문장도 토큰 수가 조금 더 많음 | 4장 `token_count.py` |

`5장 structured_output.py`는 Haiku 5.5가 툴 강제 호출(`tool_choice={"type": "tool", ...}`)을 지원하므로 모델 이름만 바꾸고 책의 설명 그대로 둡니다.

### 3. 기존 환경에서 실행할 때

이전에 설치한 패키지로는 새 모델 이름이나 `method="json_schema"`, `between_tools`가 동작하지 않을 수 있습니다. 패키지를 최신으로 올려 주세요.

```bash
pip install -U -r requirements.txt
```

이번 업데이트를 확인한 버전은 다음과 같습니다.

| 패키지 | 버전 |
|---|---|
| `anthropic` | 2.14.0 |
| `langchain` | 1.5.2 |
| `langchain-core` | 1.8.5 |
| `langchain-anthropic` | 1.7.13 |

### 4. 확인 범위

- 2~8장 예제와 11장의 구조화된 출력(`PlanStep`, `Observation`)은 실제 API로 실행해 동작을 확인했습니다.
- 9장 `main.py`는 슬랙·카카오톡 전송 함수만 가짜로 바꿔 실행했습니다. 지표·종목·뉴스 수집과 Haiku 5.5의 브리핑 작성까지 정상 동작했고, 실제 메시지 전송은 확인하지 않았습니다.
- 10장은 11장에서 확인한 것과 같은 형태의 스키마를 쓰며, 문법 검사만 했습니다.
- 11장 시뮬레이터(PyBullet)는 추가 설치가 필요해 실행하지 않았습니다.

### 5. 알아 둘 점

- **답변이 중간에 끊길 수 있습니다.** Haiku 5.5는 답변을 길게 쓰는 편이고 thinking도 `max_tokens`에 포함됩니다. 5장 `cost_guard.py`처럼 `max_tokens=1024`인 예제에서 답변이 끝까지 나오지 않으면 값을 2048 이상으로 올려 실행해 보세요.
- **출력 문장은 책과 다를 수 있습니다.** 모델이 바뀌어 답변 표현이나 길이는 책에 실린 출력 예시와 달라질 수 있지만, 예제의 흐름(툴 호출, 라우팅, 메모리 동작)은 같습니다.
