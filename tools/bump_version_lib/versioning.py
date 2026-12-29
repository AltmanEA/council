"""Pure version arithmetic behind the ``bump-version`` facade."""
from __future__ import annotations

import docmeta

from bump_version_lib.errors import BumpError


def bump_version(version: str, kind: str) -> str:
    """Return ``version`` bumped by ``kind`` (patch|minor|major).

    A trailing ``-draft`` suffix is preserved verbatim. Missing numeric
    components are treated as 0; the result always has 3 components.
    Raises BumpError for versions not matching docmeta._VERSION_RE
    (transitional alias; migration to docmeta.VERSION_RE is a separate
    named-approved task).
    """
    if not docmeta._VERSION_RE.match(version):
        raise BumpError(f"version {version!r} does not match (X|X.Y|X.Y.Z)(-draft)?")
    draft = version.endswith("-draft")
    parts = [int(p) for p in (version[:-6] if draft else version).split(".")]
    parts += [0] * (3 - len(parts))
    major, minor, patch = parts
    if kind == "patch":
        patch += 1
    elif kind == "minor":
        minor, patch = minor + 1, 0
    elif kind == "major":
        major, minor, patch = major + 1, 0, 0
    else:
        raise BumpError(f"unknown bump kind: {kind!r}")
    return f"{major}.{minor}.{patch}" + ("-draft" if draft else "")