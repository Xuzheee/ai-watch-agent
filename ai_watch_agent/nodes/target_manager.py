from __future__ import annotations

from ai_watch_agent.models import TrackingTarget


def _target_key(name: str) -> str:
    return name.strip().lower()


def _normalize_target(target: dict) -> dict:
    return TrackingTarget.model_validate(target).model_dump()


def apply_target_changes(
    current_targets: list[dict],
    add: list[str],
    remove: list[str],
) -> list[dict]:
    targets_by_key = {
        _target_key(normalized_target["canonical_name"]): normalized_target
        for target in current_targets
        for normalized_target in [_normalize_target(target)]
    }

    for name in remove:
        clean_name = name.strip()
        if not clean_name:
            continue
        target = targets_by_key.get(_target_key(clean_name))
        if target is not None:
            target["status"] = "removed"

    for name in add:
        clean_name = name.strip()
        if not clean_name:
            continue
        key = _target_key(clean_name)
        target = targets_by_key.get(key)
        if target is None:
            targets_by_key[key] = TrackingTarget.new(clean_name).model_dump()
        else:
            target["status"] = "active"

    return sorted(targets_by_key.values(), key=lambda target: target["added_at"])


def active_target_names(targets: list[dict]) -> list[str]:
    sorted_targets = sorted(
        [_normalize_target(target) for target in targets],
        key=lambda target: target["added_at"],
    )
    return [
        target["canonical_name"]
        for target in sorted_targets
        if target.get("status") == "active"
    ]


def target_manager_node(state: dict) -> dict:
    intent = state.get("user_intent", {})
    updated_targets = apply_target_changes(
        current_targets=state.get("tracking_targets", []),
        add=intent.get("targets_to_add", []),
        remove=intent.get("targets_to_remove", []),
    )
    return {"tracking_targets": updated_targets}
