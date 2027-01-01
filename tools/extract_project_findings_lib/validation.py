"""Item validation (verbatim behaviour: exact check order and messages)."""
from __future__ import annotations

import re

from extract_project_findings_lib.constants import _PROFILE_HOST_RE
from extract_project_findings_lib.constants import _SUBJECT_RE
from extract_project_findings_lib.constants import _VALID_SEVERITIES

_REQUIRED_FIELDS = ("origin", "review", "subjects", "severity",
                    "summary", "impact", "hash")


def _check_required(item: dict) -> str | None:
    for fld in _REQUIRED_FIELDS:
        if not item.get(fld):
            return f"ERROR: {fld!r} is required (empty or missing)"
    return None


def _check_profile_present(item: dict) -> str | None:
    # profile mandate (A3/B1 fail-by-construction): own 'required' message.
    if not item.get("profile"):
        return (f"ERROR: 'profile' is required (host name or 'universal'), "
                f"got {item.get('profile', '')!r}")
    return None


def _check_origin(item: dict) -> str | None:
    # origin format: <session-id>/<role> — validate structure only
    origin = item["origin"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,63}/[a-z0-9-]+$", origin):
        return f"ERROR: origin must match <session-id>/<role>, got {origin!r}"
    return None


def _check_review(item: dict) -> str | None:
    # review format: review-<name> (fails on bare 'r')
    if not re.fullmatch(r"review-[a-z0-9-]+", item["review"]):
        return f"ERROR: review must be 'review-<name>', got {item['review']!r}"
    return None


def _check_profile_format(item: dict) -> str | None:
    # 'universal' literal or a host name [a-z0-9][a-z0-9-]{1,62}; form-only (D2).
    profile = item["profile"]
    if profile != "universal" and not _PROFILE_HOST_RE.fullmatch(profile):
        return (f"ERROR: profile must be 'universal' or a host name "
                f"[a-z0-9][a-z0-9-]{{1,62}}, got {profile!r}")
    return None


def _check_severity(item: dict) -> str | None:
    if item["severity"] not in _VALID_SEVERITIES:
        return f"ERROR: severity must be one of {sorted(_VALID_SEVERITIES)}, got {item['severity']!r}"
    return None


def _check_lengths(item: dict) -> str | None:
    if len(item["summary"]) < 1 or len(item["summary"]) > 80:
        return f"ERROR: summary must be 1..80 chars, got {len(item['summary'])}"
    if len(item["impact"]) < 1 or len(item["impact"]) > 60:
        return f"ERROR: impact must be 1..60 chars, got {len(item['impact'])}"
    return None


def _check_subjects(item: dict) -> str | None:
    subj_list = [s.strip() for s in item["subjects"].split(",") if s.strip()]
    if not subj_list or len(subj_list) > 3:
        return f"ERROR: subjects must be 1..3 ids matching SUBJ-[0-9]{{3}}, got {subj_list}"
    for s in subj_list:
        if not _SUBJECT_RE.match(s):
            return f"ERROR: subject id {s!r} does not match SUBJ-[0-9]{{3}}"
    return None


def _check_hash(item: dict) -> str | None:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", item["hash"]):
        return f"ERROR: hash must match sha256:<64 hex>, got {item['hash']!r}"
    return None


_CHECKS = (_check_required, _check_profile_present, _check_origin,
           _check_review, _check_profile_format, _check_severity,
           _check_lengths, _check_subjects, _check_hash)


def validate_item(item: dict, session_id: str) -> str | None:
    """Return an error message string if *item* is invalid, else None."""
    for check in _CHECKS:
        err = check(item)
        if err:
            return err
    return None