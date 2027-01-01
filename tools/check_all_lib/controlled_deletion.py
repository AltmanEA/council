"""controlled-file-deletion advisory of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  DOC-A-16: manifest-registered documents deleted on disk.
Exact git command, stderr handling and message wording copied verbatim
from the pre-split monolith.  DOC-M-02 allows subprocess.run on git
here; tools/ itself is exempt from the skill's no-git restriction
(consensus sess-docs-rules-exemptions).
"""
import subprocess

from .finding import _finding
from .manifest_io import _load_manifest_entries


def _deleted_git_paths(root: str):
    """Result of ``git ls-files --deleted`` or None when git is unavailable
    (no git repo, non-zero rc, non-directory root, OSError) — silent skip."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "--deleted"],
            cwd=root, capture_output=True, text=True,
        )
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return None

    if result.returncode != 0:
        return None
    stderr_lower = result.stderr.lower()
    if "not a git repository" in stderr_lower:
        return None
    return result


def _tracked_manifest_paths(root: str):
    """Set of manifest-registered document paths, or None when the manifest
    is absent/unusable (AC-6: skip rather than error)."""
    entries, ok = _load_manifest_entries(root)
    if not ok:
        return None
    return {
        e["path"] for e in entries
        if isinstance(e, dict) and isinstance(e.get("path"), str)
    }


def check_controlled_file_deletion(root: str) -> list:
    """Detect manifest-registered documents deleted on disk (DOC-A-16).

    Runs ``git ls-files --deleted``; if a deleted path is registered in the
    on-disk docs-manifest.yaml it is a finding — the doc was removed from disk
    but its manifest record persists.  Medium severity, never high → never-gating.
    Returns [] when there is no git repo or no manifest."""
    result = _deleted_git_paths(root)
    if result is None:
        return []
    tracked = _tracked_manifest_paths(root)
    if tracked is None:
        return []
    findings = []
    for line in result.stdout.splitlines():
        dpath = line.strip().replace("\\", "/")
        if dpath in tracked:
            findings.append(_finding(
                "controlled-file-deletion", "medium", dpath,
                f"manifest-tracked document '{dpath}' is deleted on disk but "
                f"still registered in docs-manifest.yaml — restore it or "
                f"regenerate the manifest (tools/gen_manifest.py --write) "
                f"(DOC-A-16)"))
    return findings