"""Layer 0 – consensus evaluation pipeline."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from .types import (
    ROLE_STATUS_VALUES,
    ESCALATION_REASON_VALUES,
    BLOCKING_SEVERITIES,
    DISAGREEMENT_STANCES,
    ConsensusVerdict,
)


def evaluate_consensus(
    role_statuses: list[dict],
    *,
    core_roles: list[str] | None = None,
    computed_at: str | None = None,
) -> ConsensusVerdict:
    """Evaluate a set of role statuses and produce a ``ConsensusVerdict``.

    Decision rules (order matters):
        1. If ``core_roles`` provided and any is missing → ``blocked-escalation``,
           reason ``risk-threshold-breach``.
        2. Any role with status ``blocked-escalation`` → ``blocked-escalation``,
           reason = first such role's escalation_reason.
        3. Any role with status ``blocked-in-scope`` → ``no-consensus``.
        4. Any role with status ``concerns`` → ``conditional``.
        5. All ``agree`` → ``consensus``.

    An unknown status raises ``ValueError``.
    """

    # Inject default computed_at
    if computed_at is None:
        computed_at = datetime.now(timezone.utc).isoformat()

    # --- Validate all statuses first (fail fast) ---
    for rs in role_statuses:
        status = rs.get("status", "")
        if status not in ROLE_STATUS_VALUES:
            raise ValueError(f"Unknown status value: {status!r}")

    # Step 1: Missing core roles check
    if core_roles:
        present_ids = {rs["role_id"] for rs in role_statuses}
        for cr in core_roles:
            if cr not in present_ids:
                return _build_verdict(
                    role_statuses=role_statuses,
                    outcome="blocked-escalation",
                    escalation_reason="risk-threshold-breach",
                    blocking_subjects=[],
                    disagreement_subjects=[],
                    post_consensus_questions=[],
                    computed_at=computed_at,
                )

    # Step 2: Find first blocked-escalation
    first_blocker_esc = None
    for rs in role_statuses:
        if rs.get("status") == "blocked-escalation":
            first_blocker_esc = rs
            break

    if first_blocker_esc is not None:
        esc_reason = first_blocker_esc.get("escalation_reason")
        bs = _compute_blocking_subjects(role_statuses)
        ds = _compute_disagreement_subjects(role_statuses)
        return _build_verdict(
            role_statuses=role_statuses,
            outcome="blocked-escalation",
            escalation_reason=esc_reason,
            blocking_subjects=bs,
            disagreement_subjects=ds,
            post_consensus_questions=[],
            computed_at=computed_at,
        )

    # Step 3: blocked-in-scope → no-consensus
    has_blocked_in_scope = any(rs.get("status") == "blocked-in-scope" for rs in role_statuses)
    if has_blocked_in_scope:
        bs = _compute_blocking_subjects(role_statuses)
        ds = _compute_disagreement_subjects(role_statuses)
        return _build_verdict(
            role_statuses=role_statuses,
            outcome="no-consensus",
            escalation_reason=None,
            blocking_subjects=bs,
            disagreement_subjects=ds,
            post_consensus_questions=[],
            computed_at=computed_at,
        )

    # Step 4: concerns → conditional
    has_concerns = any(rs.get("status") == "concerns" for rs in role_statuses)
    if has_concerns:
        bs = _compute_blocking_subjects(role_statuses)
        ds = _compute_disagreement_subjects(role_statuses)
        pq = _build_post_consensus_questions(role_statuses)
        return _build_verdict(
            role_statuses=role_statuses,
            outcome="conditional",
            escalation_reason=None,
            blocking_subjects=bs,
            disagreement_subjects=ds,
            post_consensus_questions=pq,
            computed_at=computed_at,
        )

    # Step 5: all agree → consensus
    bs = _compute_blocking_subjects(role_statuses)
    ds = _compute_disagreement_subjects(role_statuses)
    pq = _build_post_consensus_questions(role_statuses)
    return _build_verdict(
        role_statuses=role_statuses,
        outcome="consensus",
        escalation_reason=None,
        blocking_subjects=bs,
        disagreement_subjects=ds,
        post_consensus_questions=pq,
        computed_at=computed_at,
    )


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _compute_blocking_subjects(role_statuses: list[dict]) -> list[str]:
    """Subject IDs from blocked roles with severity medium/high/critical."""
    blocked_statuses = {"blocked-in-scope", "blocked-escalation"}
    seen: set[str] = set()
    result: list[str] = []

    for rs in role_statuses:
        if rs.get("status") not in blocked_statuses:
            continue
        for finding in rs.get("findings", []):
            severity = finding.get("severity", "")
            if severity in BLOCKING_SEVERITIES:
                subj = finding.get("subject_id", "")
                if subj and subj not in seen:
                    seen.add(subj)
                    result.append(subj)

    result.sort()
    return result


def _compute_disagreement_subjects(role_statuses: list[dict]) -> list[str]:
    """Subject IDs that have at least one support AND one oppose stance."""
    subject_stances: dict[str, set[str]] = {}

    for rs in role_statuses:
        for finding in rs.get("findings", []):
            stance = finding.get("stance", "")
            if stance not in DISAGREEMENT_STANCES:
                continue
            subj = finding.get("subject_id", "")
            if subj:
                if subj not in subject_stances:
                    subject_stances[subj] = set()
                subject_stances[subj].add(stance)

    result = [subj for subj, stances in subject_stances.items()
              if len(stances) >= 2]
    result.sort()
    return result


def _build_post_consensus_questions(role_statuses: list[dict]) -> list[dict]:
    """Build post_consensus_questions from material_questions indices."""
    seen_texts: set[str] = set()
    questions: list[dict] = []

    for rs in role_statuses:
        open_qs = rs.get("open_questions", []) or []
        mat_indices = rs.get("material_questions", []) or []
        role_id = rs.get("role_id", "")

        for idx in mat_indices:
            try:
                qtext = open_qs[idx]
            except (IndexError, TypeError, KeyError):
                continue

            collapsed = " ".join(qtext.split()).casefold()
            if collapsed in seen_texts:
                continue
            seen_texts.add(collapsed)

            questions.append({
                "question_id": f"q{len(questions) + 1}",
                "text": qtext,
                "origin_role": role_id,
                "why": "",
                "options": None,
                "state": "pending",
            })

            if len(questions) >= 3:
                break

        if len(questions) >= 3:
            break

    return questions


def _build_verdict(
    role_statuses: list[dict],
    *,
    outcome: str,
    escalation_reason: str | None,
    blocking_subjects: list[str],
    disagreement_subjects: list[str],
    post_consensus_questions: list[dict],
    computed_at: str,
) -> ConsensusVerdict:
    """Construct a ConsensusVerdict and compute its hash."""

    session_id = ""
    if role_statuses:
        first_rs = role_statuses[0]
        sid = first_rs.get("session_id")
        if sid is not None:
            session_id = sid

    verdict_body = {
        "session_id": session_id,
        "phase_id": 4,
        "outcome": outcome,
        "role_statuses": role_statuses,
        "blocking_subjects": blocking_subjects,
        "disagreement_subjects": disagreement_subjects,
        "escalation_reason": escalation_reason,
        "post_consensus_questions": post_consensus_questions,
    }

    canonical = json.dumps(verdict_body, sort_keys=True, separators=(",", ":"))
    consensus_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return ConsensusVerdict(
        session_id=session_id,
        phase_id=4,
        outcome=outcome,
        role_statuses=list(role_statuses),
        blocking_subjects=list(blocking_subjects),
        disagreement_subjects=list(disagreement_subjects),
        escalation_reason=escalation_reason,
        computed_at=computed_at,
        post_consensus_questions=list(post_consensus_questions),
        consensus_hash=consensus_hash,
    )
