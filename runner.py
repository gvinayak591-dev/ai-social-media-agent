"""Start a run / resume a paused run. Used by CLI, cron and Slack."""
import uuid
from langgraph.types import Command
from .graph import graph


class AlreadyFinished(Exception):
    """Raised when someone tries to resume a run that is not waiting for approval."""


def start_run(topic: str):
    thread_id = str(uuid.uuid4())
    cfg = {"configurable": {"thread_id": thread_id}}
    graph.invoke({"topic": topic}, cfg)          # runs until it pauses at approval
    return thread_id, graph.get_state(cfg).values["draft"]


def resume(thread_id: str, action: str, feedback: str = ""):
    cfg = {"configurable": {"thread_id": thread_id}}
    # FIX: never resume a finished run (a double-click on Approve used to post twice)
    if not graph.get_state(cfg).next:
        raise AlreadyFinished(thread_id)
    graph.invoke(Command(resume={"action": action, "feedback": feedback}), cfg)
    s = graph.get_state(cfg)
    waiting = bool(s.next)                       # True if paused again (after a revise)
    return s.values, waiting
