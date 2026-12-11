"""Projection module — read-only state snapshot."""


def project(store, *, last_event_id=None):
    """Build a projection dict from *store* with exactly ten keys.

    Parameters
    ----------
    store : ProjectionStore
        Provides read_manifest(), read_events_list(), read_open_escalation().
    last_event_id : str or None
        Event-ID argument used to slice ``changed_since_last_view``.
        (Do not confuse with the output key of the same name.)

    Returns
    -------
    dict with keys:
        session_id, mode, current_phase, phase_state,
        pending_operator_action, escalation_id, resume_phase,
        last_event_id, changed_since_last_view, artifacts.
    """

    manifest = store.read_manifest()
    events = store.read_events_list() or []
    open_esc = store.read_open_escalation()

    # Values derived from manifest (None-safe).
    _m = manifest or {}

    session_id = _m.get("session_id") if isinstance(_m, dict) else None
    mode = _m.get("mode") if isinstance(_m, dict) else None
    current_phase = _m.get("current_phase") if isinstance(_m, dict) else None
    phase_state = _m.get("phase_state") if isinstance(_m, dict) else None
    pending_operator_action = (
        _m.get("pending_operator_action") if isinstance(_m, dict) else None
    )

    # Escalation fields.
    escalation_id = open_esc.get("escalation_id") if open_esc else None
    resume_phase = open_esc.get("resume_phase") if open_esc else None

    # Artifacts: always a dict.
    artifacts = _m.get("artifacts", {}) if isinstance(_m, dict) else {}

    # last_event_id OUTPUT = ID of last event in list (or None).
    out_last_event_id = events[-1]["event_id"] if events else None

    # changed_since_last_view slicing.
    if last_event_id is None:
        changed = list(events)
    else:
        idx = None
        for _i, ev in enumerate(events):
            if ev["event_id"] == last_event_id:
                idx = _i
                break
        changed = events[idx + 1:] if idx is not None else list(events)

    return {
        "session_id": session_id,
        "mode": mode,
        "current_phase": current_phase,
        "phase_state": phase_state,
        "pending_operator_action": pending_operator_action,
        "escalation_id": escalation_id,
        "resume_phase": resume_phase,
        "last_event_id": out_last_event_id,
        "changed_since_last_view": changed,
        "artifacts": artifacts,
    }
