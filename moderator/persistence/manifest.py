"""SessionManifest dataclass, hash computation, and hash-chain validation."""

import os
import json
import hashlib

from .atomic import atomic_write
from .paths import manifest as manifest_path_func


__all__ = [
    "SessionManifest",
    "compute_manifest_hash",
    "write_manifest",
    "validate_chain",
    "ManifestChainError",
    "ManifestMissingError",
]


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class ManifestChainError(Exception):
    """The hash chain is broken or tampered."""

    def __init__(self, code: str = "IO.002", detail: str = ""):
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}" if detail else code)


class ManifestMissingError(Exception):
    """No manifest.json found in the session directory."""

    pass


# ---------------------------------------------------------------------------
# Dataclass
# ---------------------------------------------------------------------------


class SessionManifest:
    """Immutable-ish manifest container — all fields from service-contract."""

    __slots__ = (
        "schema_version",
        "session_id",
        "mode",
        "scenario_id",
        "task_ref",
        "current_phase",
        "excluded_core_roles",
        "no_consensus_budget",
        "phase_state",
        "active_roles",
        "pending_operator_action",
        "configuration_source",
        "role_agent_config",
        "artifacts",
        "created_at",
        "updated_at",
        "manifest_hash",
        "previous_manifest_hash",
        # Optional / brief fields
        "brief_version",
        "pre_phase_0",
        "clari_pass_skipped",
        "skip_reason",
        "supplement_override_active",
        "supplement_frozen",
        "questionnaire_version",
        "operator_approval",
        "pre_check_override",
    )

    def __init__(
        self,
        schema_version: int = 1,
        session_id: str = "",
        mode: str = "",
        scenario_id: str = "",
        task_ref: str = "",
        current_phase: int = 0,
        excluded_core_roles: list | None = None,
        no_consensus_budget: int = 0,
        phase_state: str = "",
        active_roles: list | None = None,
        pending_operator_action=None,
        configuration_source: str = "",
        role_agent_config: dict | None = None,
        artifacts: dict | None = None,
        created_at: str = "",
        updated_at: str = "",
        manifest_hash: str | None = None,
        previous_manifest_hash: str | None = None,
        # Optional / brief fields
        brief_version: int | None = None,
        pre_phase_0: dict | None = None,
        clari_pass_skipped: bool | None = None,
        skip_reason: str | None = None,
        supplement_override_active: bool | None = None,
        supplement_frozen: bool | None = None,
        questionnaire_version: int | None = None,
        operator_approval: dict | None = None,
        pre_check_override: bool | None = None,
    ):
        self.schema_version = schema_version
        self.session_id = session_id
        self.mode = mode
        self.scenario_id = scenario_id
        self.task_ref = task_ref
        self.current_phase = current_phase
        self.excluded_core_roles = excluded_core_roles or []
        self.no_consensus_budget = no_consensus_budget
        self.phase_state = phase_state
        self.active_roles = active_roles or []
        self.pending_operator_action = pending_operator_action
        self.configuration_source = configuration_source
        self.role_agent_config = role_agent_config or {}
        self.artifacts = artifacts or {}
        self.created_at = created_at
        self.updated_at = updated_at
        self.manifest_hash = manifest_hash
        self.previous_manifest_hash = previous_manifest_hash
        self.brief_version = brief_version
        self.pre_phase_0 = pre_phase_0
        self.clari_pass_skipped = clari_pass_skipped
        self.skip_reason = skip_reason
        self.supplement_override_active = supplement_override_active
        self.supplement_frozen = supplement_frozen
        self.questionnaire_version = questionnaire_version
        self.operator_approval = operator_approval
        self.pre_check_override = pre_check_override

    def to_dict(self) -> dict:
        """Return a plain dict suitable for JSON serialisation."""
        d = {}
        for attr in self.__slots__:
            val = getattr(self, attr)
            if val is not None:
                d[attr] = val
        return d


# ---------------------------------------------------------------------------
# Hash functions
# ---------------------------------------------------------------------------


def compute_manifest_hash(manifest_dict: dict) -> str:
    """SHA-256 hash of *manifest_dict* with ``manifest_hash`` omitted.

    Canonical form: sorted keys, compact separators.
    """
    payload = {k: v for k, v in manifest_dict.items() if k != "manifest_hash"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Write / validate
# ---------------------------------------------------------------------------


def write_manifest(store: str, manifest: dict, previous_hash: str | None) -> dict:
    """Atomically write *manifest* to ``manifest.json`` inside *store*.

    Sets ``previous_manifest_hash`` and computes ``manifest_hash`` before
    writing.  Returns the written manifest dict.
    """
    working = dict(manifest)
    working["previous_manifest_hash"] = previous_hash
    working["manifest_hash"] = compute_manifest_hash(working)

    path = manifest_path_func(store)
    atomic_write(path, json.dumps(working, sort_keys=True, indent=2))
    return working


def _find_phase_manifests(root: str) -> list[dict]:
    """Find phase-N.json files that have manifest_hash, ordered by mtime oldest first."""
    candidates = []
    try:
        entries = os.listdir(root)
    except OSError:
        return []

    for name in entries:
        if name.startswith("phase-") and name.endswith(".json"):
            fpath = os.path.join(root, name)
            if os.path.isfile(fpath):
                candidates.append(fpath)

    candidates.sort(key=lambda p: os.path.getmtime(p))
    result = []
    for fpath in candidates:
        try:
            with open(fpath, "r", encoding="utf-8") as fh:
                data = json.loads(fh.read())
            if "manifest_hash" in data:
                result.append(data)
        except (json.JSONDecodeError, OSError):
            continue
    return result


def validate_chain(root: str) -> None:
    """Validate the hash chain stored at ``root/manifest.json``.

    Raises ``ManifestMissingError`` when the file does not exist, or
    ``ManifestChainError(code="IO.002")`` on any mismatch.

    Verification procedure:
      1. Read manifest.json, recompute its own hash → must match stored hash.
      2. If previous_manifest_hash is present, verify by walking the chain
         through known phase manifests in the same directory.
    """
    path = manifest_path_func(root)
    if not os.path.isfile(path):
        raise ManifestMissingError(f"No manifest.json found in {root}")

    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.loads(fh.read())
    except OSError:
        raise ManifestMissingError(f"Cannot read manifest.json in {root}")

    # 1. Verify own hash
    computed = compute_manifest_hash(raw)
    stored_hash = raw.get("manifest_hash")
    if computed != stored_hash:
        raise ManifestChainError(
            code="IO.002",
            detail=f"computed {computed} != stored {stored_hash}",
        )

    # 2. Verify previous_manifest_hash chain
    prev_hash = raw.get("previous_manifest_hash")
    if prev_hash is not None:
        _verify_prev_hash(root, prev_hash)


def _verify_prev_hash(root: str, expected_prev_hash: str) -> None:
    """Walk backward through known manifest hashes in phase files."""
    seen_hashes: set[str] = {expected_prev_hash}
    pointer_hash = expected_prev_hash
    while pointer_hash is not None:
        found = False
        manifests = _find_phase_manifests(root)
        for mf in reversed(manifests):
            if mf.get("manifest_hash") == pointer_hash:
                next_prev = mf.get("previous_manifest_hash")
                if next_prev is not None:
                    if next_prev in seen_hashes:
                        raise ManifestChainError(
                            code="IO.002",
                            detail=f"Circular chain detected at hash {next_prev}",
                        )
                    seen_hashes.add(next_prev)
                    pointer_hash = next_prev
                    found = True
                    break
        if not found:
            break
