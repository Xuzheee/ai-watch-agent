from __future__ import annotations

from langgraph.graph import END, StateGraph

from ai_watch_agent.collectors.mock import MockCollector
from ai_watch_agent.config import Settings
from ai_watch_agent.nodes.cleaner import cleaner_node
from ai_watch_agent.nodes.evidence_aggregator import classifier_node, evidence_aggregator_node
from ai_watch_agent.nodes.intent_parser import intent_parser_node
from ai_watch_agent.nodes.query_planner import query_planner_node
from ai_watch_agent.nodes.report_generator import report_generator_node
from ai_watch_agent.nodes.target_manager import target_manager_node
from ai_watch_agent.state import AgentState


TARGET_ONLY_INTENTS = {"add_target", "remove_target", "update_target", "list_targets", "unknown"}


def _reset_turn_outputs(state: dict) -> dict:
    next_state = dict(state)
    next_state["query_plan"] = []
    next_state["cleaned_items"] = []
    next_state["classified_items"] = []
    next_state["evidence_groups"] = []
    next_state["report"] = ""
    next_state["report_quality_score"] = 0.0
    return next_state


def _route_after_targets(state: dict) -> str:
    intent_type = state.get("user_intent", {}).get("intent_type")
    if intent_type in TARGET_ONLY_INTENTS:
        return "end"
    return "plan"


def collect_node(state: dict) -> dict:
    collector = MockCollector()
    return {"raw_items": collector.collect(state.get("query_plan", []))}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("intent_parser", intent_parser_node)
    graph.add_node("target_manager", target_manager_node)
    graph.add_node("query_planner", query_planner_node)
    graph.add_node("collect", collect_node)
    graph.add_node("cleaner", cleaner_node)
    graph.add_node("classifier", classifier_node)
    graph.add_node("evidence", evidence_aggregator_node)
    graph.add_node("report", report_generator_node)

    graph.set_entry_point("intent_parser")
    graph.add_edge("intent_parser", "target_manager")
    graph.add_conditional_edges(
        "target_manager",
        _route_after_targets,
        {
            "end": END,
            "plan": "query_planner",
        },
    )
    graph.add_edge("query_planner", "collect")
    graph.add_edge("collect", "cleaner")
    graph.add_edge("cleaner", "classifier")
    graph.add_edge("classifier", "evidence")
    graph.add_edge("evidence", "report")
    graph.add_edge("report", END)
    return graph.compile()


def run_turn(state: dict, message: str, settings: Settings | None = None) -> dict:
    settings = settings or Settings()
    next_state = _reset_turn_outputs(state)
    next_state["messages"] = [
        *state.get("messages", []),
        {"role": "user", "content": message},
    ]

    next_state.update(intent_parser_node(next_state))
    next_state.update(target_manager_node(next_state))

    intent_type = next_state.get("user_intent", {}).get("intent_type")
    if intent_type in TARGET_ONLY_INTENTS:
        return next_state

    next_state.update(query_planner_node(next_state))

    collector = MockCollector()
    raw_items = collector.collect(next_state.get("query_plan", []))
    next_state["raw_items"] = [*next_state.get("raw_items", []), *raw_items]

    next_state.update(cleaner_node(next_state))
    next_state.update(classifier_node(next_state))
    next_state.update(evidence_aggregator_node(next_state))
    next_state.update(report_generator_node(next_state))
    return next_state
