"""LLM wrapper. Falls back to a fake model so you can test without an API key."""
import os


class FakeLLM:
    def invoke(self, prompt: str) -> str:
        if "FEEDBACK" in prompt:
            return "(revised) Agents need a human in the loop. Approval before posting = trust. #AI"
        return "Most AI agents fail in prod, not in demos. Add human approval + memory first. #AI #LangGraph"


class RealLLM:
    def __init__(self):
        from langchain_anthropic import ChatAnthropic
        self.m = ChatAnthropic(model=os.getenv("MODEL", "claude-sonnet-4-5"), temperature=0.7)

    def invoke(self, prompt: str) -> str:
        return self.m.invoke(prompt).content


def get_llm():
    return RealLLM() if os.getenv("ANTHROPIC_API_KEY") else FakeLLM()
