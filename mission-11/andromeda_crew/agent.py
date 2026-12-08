"""
Squadron Winograd — Mission 11, Part 5 (Track A: Google ADK 2.0 `adk web` studio)

Run from the mission-11/ directory after `pip install -r requirements.txt` and setting GOOGLE_API_KEY:
    python -m google.adk.cli web --port 8000 .
Open http://localhost:8000 and select `andromeda_crew`.

Agents:
- HarborCoordinator (root): delegates route work to RouteSpecialist as an AgentTool
- RouteSpecialist: proposes a lane plan for the convoy
- RiskCritic: reviews the plan for hazards
- dock_gate (@node): deterministic check that the plan names every required lane
"""

from google.adk import Context, Event
from google.adk.agents import LlmAgent
from google.adk.tools import agent_tool
from google.adk.workflow import node

LITE_MODEL = "gemini-flash-lite-latest"
REQUIRED_LANES = ("LANE-N", "LANE-S")

route_specialist = LlmAgent(
    name="RouteSpecialist",
    model=LITE_MODEL,
    description="Drafts a convoy lane plan for the harbor transfer.",
    instruction=(
        "You plan a convoy transfer through a harbor with two channels, LANE-N and LANE-S. "
        "Reply with a short plan that names both lanes, a lane_choice, an ETA in minutes, and the "
        "draft load in tonnes."
    ),
)

risk_critic = LlmAgent(
    name="RiskCritic",
    model=LITE_MODEL,
    description="Reviews a convoy plan for hazards such as swell, tide and berth clashes.",
    instruction=(
        "You review a harbor convoy plan. Check swell and tide limits, berth clashes and the load. "
        "Return a verdict (GO or HOLD) and a list of corrections."
    ),
)


@node(name="dock_gate")
async def dock_gate(ctx: Context, plan_text: str) -> dict:
    """Deterministic check that the draft names every required lane."""
    missing = [lane for lane in REQUIRED_LANES if lane not in str(plan_text)]
    return {"problems": "" if not missing else f"Plan misses lanes: {missing}"}


@node(rerun_on_resume=True)
async def convoy_review_loop(ctx: Context, request: str):
    """Bounded review loop: draft, gate, critique and redraft at most three times."""
    draft = await ctx.run_node(route_specialist, request)
    gate = await ctx.run_node(dock_gate, draft)
    rounds = 0
    while gate["problems"] and rounds < 3:
        rounds += 1
        yield Event(state={"draft": draft, "problems": gate["problems"], "round": rounds})
        draft = await ctx.run_node(risk_critic, {"draft": draft, "problems": gate["problems"]})
        gate = await ctx.run_node(dock_gate, draft)
    yield Event(output=draft)


root_agent = LlmAgent(
    name="HarborCoordinator",
    model=LITE_MODEL,
    description="Coordinates the harbor convoy transfer for Squadron Winograd.",
    instruction=(
        "Coordinate a harbor convoy transfer. First call RouteSpecialist to draft the lane plan, "
        "then call RiskCritic to review it, and only then give the final dispatch decision."
    ),
    tools=[
        agent_tool.AgentTool(agent=route_specialist),
        agent_tool.AgentTool(agent=risk_critic),
    ],
)
