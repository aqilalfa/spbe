import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "backend"))

from app.agentic.base import AgentResult, BaseAgent, PlanningAgent, ToolRegistry
from app.agentic.orchestrator import AgenticOrchestrator


class StubPlanner(PlanningAgent):
    def __init__(self):
        super().__init__(name="Stub Planner", description="")

    async def _run(self, agent_input):
        plan = {
            "steps": [
                {"action": "hierarchy"},
                {"action": "synthesis"},
            ],
            "max_iterations": 1,
        }
        result = AgentResult(success=True, observations={"plan": plan})
        result.next_actions = plan["steps"]
        result.metrics["max_iterations"] = 1
        return result


class StubAgent(BaseAgent):
    def __init__(self, name: str, *, observations=None, raw_output=None, success=True):
        super().__init__(name=name, description="")
        self._result = AgentResult(
            success=success,
            observations=observations or {},
            raw_output=raw_output,
        )

    async def _run(self, agent_input):
        return self._result


@pytest.mark.asyncio
async def test_agentic_orchestrator_returns_answer():
    planner = StubPlanner()
    tools = ToolRegistry()

    hierarchy_agent = StubAgent("Hierarchy", observations={"hierarchy": {"hierarchy_detected": True}})
    synthesis_agent = StubAgent("Synthesis", raw_output="Jawaban akhir", observations={"answer": "Jawaban akhir"})
    verification_agent = StubAgent(
        "Verification",
        observations={"verification": {"is_complete": True}},
        success=True,
    )

    orchestrator = AgenticOrchestrator(
        planner=planner,
        tools=tools,
        hierarchy_agent=hierarchy_agent,
        synthesis_agent=synthesis_agent,
        verification_agent=verification_agent,
    )

    result = await orchestrator.run(query="Apa itu SPBE?", documents=[], context=None)

    assert result["success"] is True
    assert result["answer"] == "Jawaban akhir"
    assert result["fallback"] is False


def test_follow_up_instructions_include_missing_roles():
    planner = StubPlanner()
    tools = ToolRegistry()
    orchestrator = AgenticOrchestrator(planner=planner, tools=tools)

    state = {"observations": {"hierarchy": {"missing_roles": ["Pelaksana Utama"]}}}
    instructions = orchestrator._build_follow_up_instructions(state, [])

    assert "Pelaksana Utama" in instructions

