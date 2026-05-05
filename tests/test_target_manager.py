import json

from ai_watch_agent.models import TrackingTarget
from ai_watch_agent.nodes.target_manager import (
    active_target_names,
    apply_target_changes,
    target_manager_node,
)


def test_add_targets_to_empty_list():
    targets = apply_target_changes([], add=["Claude", "GPT-4o"], remove=[])

    assert active_target_names(targets) == ["Claude", "GPT-4o"]


def test_add_target_is_idempotent_case_insensitive():
    targets = apply_target_changes([], add=["Claude"], remove=[])
    targets = apply_target_changes(targets, add=["claude"], remove=[])

    assert active_target_names(targets) == ["Claude"]


def test_remove_target_marks_removed():
    targets = apply_target_changes([], add=["Claude", "Gemini"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Claude"])

    assert active_target_names(targets) == ["Gemini"]
    removed = [target for target in targets if target["canonical_name"] == "Claude"][0]
    assert removed["status"] == "removed"


def test_remove_then_add_reactivates_existing_target():
    targets = apply_target_changes([], add=["Claude"], remove=[])
    targets = apply_target_changes(targets, add=[], remove=["Claude"])
    targets = apply_target_changes(targets, add=["Claude"], remove=[])

    assert active_target_names(targets) == ["Claude"]
    assert len(targets) == 1


def test_active_target_names_preserves_added_at_order():
    targets = [
        TrackingTarget.new("Claude").model_dump(),
        TrackingTarget.new("GPT-4o").model_dump(),
        TrackingTarget.new("Gemini").model_dump(),
    ]
    targets[0]["status"] = "removed"

    assert active_target_names(targets) == ["GPT-4o", "Gemini"]


def test_apply_target_changes_normalizes_json_reloaded_targets():
    target = TrackingTarget.new("Claude").model_dump()
    reloaded_targets = json.loads(json.dumps([target], default=str))

    targets = apply_target_changes(reloaded_targets, add=["Gemini"], remove=[])

    assert active_target_names(targets) == ["Claude", "Gemini"]


def test_target_manager_node_reads_user_intent_changes():
    state = {
        "tracking_targets": apply_target_changes([], add=["Claude"], remove=[]),
        "user_intent": {
            "targets_to_add": ["Gemini"],
            "targets_to_remove": ["Claude"],
        },
    }

    result = target_manager_node(state)

    assert list(result.keys()) == ["tracking_targets"]
    assert active_target_names(result["tracking_targets"]) == ["Gemini"]
