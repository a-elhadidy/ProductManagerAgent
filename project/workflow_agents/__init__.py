"""
workflow_agents
===============

A small library of LLM-powered agents used to build agentic workflows.

Agents
------
DirectPromptAgent
    Sends the user prompt straight to the LLM (no system prompt).
AugmentedPromptAgent
    Adds a persona via a system prompt.
KnowledgeAugmentedPromptAgent
    Adds a persona *and* a fixed body of knowledge; answers only from it.
RAGKnowledgePromptAgent
    Chunks a large text, embeds it, and answers from the most similar chunk.
EvaluationAgent
    Runs a worker agent, judges its answer against criteria, and loops
    with correction instructions until accepted or ``max_interactions``.
RoutingAgent
    Embeds a prompt, compares it to each route's description (cosine
    similarity) and calls the best route's ``func``.
ActionPlanningAgent
    Turns a high-level prompt into a list of actionable steps.

Usage
-----
    from workflow_agents import KnowledgeAugmentedPromptAgent, EvaluationAgent

    worker = KnowledgeAugmentedPromptAgent(api_key, persona, knowledge)
    judge = EvaluationAgent(api_key, eval_persona, criteria, worker, 10)
    result = judge.evaluate("Write user stories for the product")
    print(result["final_response"])
"""

from .base_agents import (
    DirectPromptAgent,
    AugmentedPromptAgent,
    KnowledgeAugmentedPromptAgent,
    RAGKnowledgePromptAgent,
    EvaluationAgent,
    RoutingAgent,
    ActionPlanningAgent,
)

__version__ = "1.0.0"

__all__ = [
    "DirectPromptAgent",
    "AugmentedPromptAgent",
    "KnowledgeAugmentedPromptAgent",
    "RAGKnowledgePromptAgent",
    "EvaluationAgent",
    "RoutingAgent",
    "ActionPlanningAgent",
    "format_project_plan",
    "DEFAULT_CHAT_MODEL",
    "DEFAULT_EMBEDDING_MODEL",
]

# Models used by the agents in base_agents.py (kept here for reference).
DEFAULT_CHAT_MODEL = "gpt-4.1-mini"
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-large"


# ---------------------------------------------------------------------------
# Public alias: RoutingAgent.route()
# ---------------------------------------------------------------------------
# The project specification names the routing method ``route()``, while
# base_agents.py implements it as ``route_prompt()``. Expose both names so
# either call works, without changing base_agents.py.
if not hasattr(RoutingAgent, "route"):
    RoutingAgent.route = RoutingAgent.route_prompt


# ---------------------------------------------------------------------------
# Helper: build one consolidated, labelled project plan
# ---------------------------------------------------------------------------
_SECTION_TITLES = {
    "stories": "USER STORIES (Product Manager)",
    "features": "PRODUCT FEATURES (Program Manager)",
    "tasks": "ENGINEERING TASKS (Development Engineer)",
    "other": "OTHER OUTPUT",
}


def _classify_step(text):
    """Guess which section a completed step belongs to from its content."""
    lowered = text.lower()
    if "task id" in lowered:
        return "tasks"
    if "feature name" in lowered:
        return "features"
    if "as a " in lowered and "so that" in lowered:
        return "stories"
    return "other"


def format_project_plan(completed_steps, title="FINAL PROJECT PLAN"):
    """
    Combine the results of every workflow step into a single plan string,
    grouped into clearly labelled sections:

        USER STORIES -> PRODUCT FEATURES -> ENGINEERING TASKS

    Parameters
    ----------
    completed_steps : list[str]
        The results returned by ``RoutingAgent.route()`` for each step.
    title : str
        Heading printed at the top of the plan.

    Returns
    -------
    str
        The consolidated project plan.
    """
    sections = {key: [] for key in _SECTION_TITLES}
    for step in completed_steps:
        if not step:
            continue
        text = str(step).strip()
        sections[_classify_step(text)].append(text)

    bar = "=" * 70
    lines = [bar, title.center(70), bar]
    for key, heading in _SECTION_TITLES.items():
        if key == "other" and not sections[key]:
            continue
        lines.append("")
        lines.append(f"## {heading}")
        lines.append("-" * 70)
        lines.append("\n\n".join(sections[key]) if sections[key] else "(none produced)")
    return "\n".join(lines)
