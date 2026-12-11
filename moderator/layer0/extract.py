"""Layer 0 – extract: parse structured review text into RoleStatus."""

from __future__ import annotations

from .types import (
    ROLE_STATUS_VALUES,
    ESCALATION_REASON_VALUES,
    VALID_PHASES,
    REVIEW_ID_RE,
    ROLE_ID_RE,
    SESSION_ID_RE,
    _parse_marker,
    _compute_hash,
    RoleStatus,
    InvalidFormat,
)


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------

def extract_role_status(
    review_text: str,
    role_id: str | None = None,
    session_id: str | None = None,
) -> RoleStatus | InvalidFormat:
    """Parse a structured review text and return ``RoleStatus`` or ``InvalidFormat``.

    Parameters
    ----------
    review_text : str
        The raw review text containing ``**Key:** value`` marker lines.
    role_id : str | None
        Optional envelope-level role identifier.  When provided and non-None,
        overrides the ``**Role:**`` marker.  A conflict between the two
        values produces an ``InvalidFormat`` error.
    session_id : str | None
        Optional envelope-level session identifier with the same semantics
        as ``role_id`` applied to the ``**Session:**`` marker.
    """

    INVALID_CODE = "invalid-format"

    def _invalid() -> InvalidFormat:
        return InvalidFormat(
            error_code=INVALID_CODE,
            raw_text_hash=_compute_hash(review_text),
            role_id=role_id,
            session_id=session_id,
        )

    # --- parse required markers (contractual format: **Key:** value) ---
    statuses = _parse_marker(review_text, "Status:")
    phases   = _parse_marker(review_text, "Phase:")
    reviews  = _parse_marker(review_text, "Review:")

    if not statuses:
        return _invalid()
    if len(statuses) > 1:
        return _invalid()

    if len(phases) > 1:
        return _invalid()
    if len(reviews) > 1:
        return _invalid()

    status_val = statuses[0].strip()
    phase_raw  = phases[0].strip() if phases else ""
    review_val = reviews[0].strip() if reviews else ""

    # --- validate values ---
    if status_val not in ROLE_STATUS_VALUES:
        return _invalid()

    try:
        phase_id = int(phase_raw)
    except (ValueError, TypeError):
        return _invalid()
    if phase_id not in VALID_PHASES:
        return _invalid()

    if not REVIEW_ID_RE.match(review_val):
        return _invalid()

    # --- optional markers ---
    roles_list     = _parse_marker(review_text, "Role:")
    sessions_list  = _parse_marker(review_text, "Session:")

    marker_role      = roles_list[0].strip()  if roles_list else None
    marker_session   = sessions_list[0].strip() if sessions_list else None

    # Validate formats first (before conflict checking — malformed line is invalid regardless)
    if marker_role is not None and not ROLE_ID_RE.match(marker_role):
        return _invalid()
    if marker_session is not None and not SESSION_ID_RE.match(marker_session):
        return _invalid()

    # --- resolve role_id / session_id with envelope precedence ---
    # Conflict detection: when BOTH envelope and marker present and differ
    if role_id is not None and marker_role is not None and role_id != marker_role:
        return _invalid()
    if session_id is not None and marker_session is not None and session_id != marker_session:
        return _invalid()

    resolved_role      = role_id      if role_id      is not None else marker_role
    resolved_session   = session_id   if session_id    is not None else marker_session

    # --- escalation check ---
    esc_markers  = _parse_marker(review_text, "Escalation reason:")
    esc_reason   = esc_markers[0].strip() if esc_markers else None

    if status_val == "blocked-escalation":
        if not esc_reason or esc_reason not in ESCALATION_REASON_VALUES:
            return _invalid()
    else:
        # Non-blocked status must not have an escalation reason
        if esc_reason is not None and esc_reason in ESCALATION_REASON_VALUES:
            return _invalid()

    # --- build successful result ---
    return RoleStatus(
        role_id=resolved_role,
        status=status_val,
        phase_id=phase_id,
        source_review_id=review_val,
        escalation_reason=esc_reason,
        extraction="parsed",
        raw_text_hash=_compute_hash(review_text),
        session_id=resolved_session,
    )
