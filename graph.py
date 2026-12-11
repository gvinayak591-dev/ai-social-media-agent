"""The brain: a LangGraph workflow with a human-in-the-loop pause."""
import sqlite3
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt

from .llm import get_llm
from .publisher import publish

llm = get_llm()


class State(TypedDict, total=False):
    topic: str
    draft: str
    decision: str      # approve | revise | reject
    feedback: str
    post_id: str
    revisions: int


def generate(state: State) -> State:
    if state.get("feedback"):
        prompt = (f"Rewrite this social post.\nPOST: {state['draft']}\n"
                  f"FEEDBACK: {state['feedback']}\nKeep it under 280 chars.")
    else:
        prompt = (f"Write a short, engaging LinkedIn/X post (max 280 chars) "
                  f"about: {state['topic']}. Add 2 hashtags.")
    return {"draft": llm.invoke(prompt), "revisions": state.get("revisions", 0) + 1}


def human_approval(state: State) -> State:
    # Graph PAUSES here and is saved to the DB. It resumes when a human answers.
    answer = interrupt({"draft": state["draft"], "topic": state["topic"]})
    return {"decision": answer["action"], "feedback": answer.get("feedback", "")}


def post(state: State) -> State:
    return {"post_id": publish(state["draft"])}


def route(state: State) -> str:
    if state["decision"] == "approve":
        return "post"
    if state["decision"] == "revise" and state.get("revisions", 0) < 5:
        return "generate"
    return END


def build_graph():
    g = StateGraph(State)
    g.add_node("generate", generate)
    g.add_node("human_approval", human_approval)
    g.add_node("post", post)
    g.add_edge(START, "generate")
    g.add_edge("generate", "human_approval")
    g.add_conditional_edges("human_approval", route, ["post", "generate", END])
    g.add_edge("post", END)
    conn = sqlite3.connect("agent_state.db", check_same_thread=False)
    return g.compile(checkpointer=SqliteSaver(conn))


graph = build_graph()
