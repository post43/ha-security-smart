"""Read-only detector supervision. No commands or notification policy."""
HAZARDS = {"smoke", "gas", "heat", "carbon_monoxide"}
DIAGNOSTICS = {"binary_sensor": {"battery", "problem", "tamper", "connectivity"},
               "sensor": {"battery", "signal_strength"}}


def transition(before, after):
    """Distinguish observed edges from snapshots after a telemetry gap."""
    valid = ("on", "off")
    if before == after:
        return None
    if before in valid:
        return after if after in valid else "lost"
    if before is not None and after in valid:
        return "restored_" + after
    return None


def classify(eid, state, entry):
    if not eid.startswith("binary_sensor."):
        return None
    dc = state.attributes.get("device_class") if state else None
    dc = dc or getattr(entry, "device_class", None) or getattr(entry, "original_device_class", None)
    return dc if dc in HAZARDS else None


def telemetry(items, get_state):
    result = []
    for item in items:
        if item.disabled_by or item.hidden_by:
            continue
        key = item.entity_id
        domain = key.partition(".")[0]
        if domain not in DIAGNOSTICS:
            continue
        state = get_state(key)
        dc = (state.attributes.get("device_class") if state else None) or getattr(item, "original_device_class", None)
        if dc in DIAGNOSTICS[domain]:
            result.append({"id": key, "kind": dc})
    return result
