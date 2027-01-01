"""Finding-dict factory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. EventSink-shaped finding contract: flat dict, exact keys, no
document text.
"""


def _finding(rule: str, severity: str, file: str, description: str) -> dict:
    """EventSink-shaped finding: flat dict, required keys, no document text."""
    return {"rule": rule, "severity": severity, "file": file, "description": description}