"""Corpus mixins: file-token resolution against docs and implementation roots.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Resolution order is behavior (rule-4 resolver posture): the
containing-file path first, then the containing directory, then each
docs root, then a corpus-unique basename; the core root is consulted
only on host miss (AC-3, read-only).
"""
import os
import re

from .constants import _DOC_ROOTS, _MD_LINK_RE
from .corpus_base import _core_root_resolve


class _CorpusResolveMixin:
    """Candidate-path building and file-token resolution."""

    def _docs_candidates(self, token: str, source_rel: str) -> list:
        """Candidate docs paths for a file token, in order: containing-file-
        relative first (joined against the file path, so `../index.md` from
        `planned-architecture/layer-2.md` lands on `planned-architecture/index.md`),
        then directory-relative (markdown link semantics), then each docs-root
        relative (canonical identifier style, tried against docs/spec/,
        docs/guide/, docs/en/), then corpus-unique basename; additionally, a
        token ending in `/<name>/index.md` collapses to `/<name>.md` (a
        folder-style identifier for a flat same-name file, e.g.
        `error-management/index.md` -> `error-management.md`). Paths that
        escape every docs root (normpath outside the tree) are rejected."""
        token = token.strip().strip("/").removeprefix("./")
        cands = []

        def add(cand):
            cand = cand.replace("\\", "/")
            roots = [r for r in _DOC_ROOTS if cand.startswith(r)]
            for root in roots:
                if cand not in cands:
                    cands.append(cand)
                stem = cand[len(root):]
                flat = None
                if stem.endswith("/index.md"):
                    flat = root + stem[: -len("/index.md")] + ".md"
                elif stem.endswith("/README.md"):
                    flat = root + stem[: -len("/README.md")] + ".md"
                if flat and flat not in cands:
                    cands.append(flat)

        add(os.path.normpath(os.path.join(source_rel, token)))
        add(os.path.normpath(os.path.join(os.path.dirname(source_rel), token)))
        if token.startswith(_DOC_ROOTS):
            add(token)
        else:
            for root in _DOC_ROOTS:
                add(root + token)
        base = token.rsplit("/", 1)[-1]
        self._ensure_corpus_indexes()
        unique = self._basename_unique.get(base)
        if unique and len(unique) == 1:
            add(next(iter(unique)))
        return cands

    def _impl_candidates(self, token: str, source_rel: str) -> list:
        """Candidate implementation-file paths (repo-relative): repo-root
        first, then source-relative; corpus-unique basename restricted to the
        implementation roots (no cross-tree collisions with docs/en)."""
        token = token.strip().strip("/").removeprefix("./")
        cands = []
        for cand in (token, os.path.normpath(
                os.path.join(os.path.dirname(source_rel), token)).replace("\\", "/")):
            if cand.startswith("..") or not cand.endswith(".md"):
                continue
            if self.is_implementation_file(cand) and cand not in cands:
                cands.append(cand)
        return cands

    def in_impl_territory(self, token: str) -> bool:
        """True when token SITS in implementation-file territory (AGENTS.md
        §1.6: root-level *.md, fallback/, .agents/) — regardless of whether
        the file currently exists. Used to cap broken-reference findings to
        LOW `exempt-reference`: implementation files are deliberately outside
        docs/ (frozen or workspace-local, e.g. `fallback/index.md` absent in
        the dev workspace per AGENTS.md §1.8), so their unresolvability is
        permanent noise, not a live broken link. Accepted trade-off: a typo
        in a root-level *.md name yields LOW instead of HIGH."""
        token = token.strip().strip("/").removeprefix("./")
        return (token.startswith("fallback/") or token.startswith(".agents/")
                or ("/" not in token and token.endswith(".md")))

    def resolve_file(self, token: str, source_rel: str):
        """Resolve a file-reference token to a corpus-relative docs/en path.

        Accepted forms (in order): a path relative to the source file's own
        directory (markdown relative links, e.g. `../index.md`); repo-relative
        `docs/en/...`; a path relative to docs/en (canonical identifier style,
        e.g. `documenter-service/x.md`); a corpus-unique bare basename.
        Returns relative path if the file exists on disk, else None.

        When --core-root was provided and the host lookup fails, falls back
        to the core root's <core_root>/docs/en/ as a read-only resolution space.
        """
        token = token.strip().strip("/").removeprefix("./")
        for cand in self._docs_candidates(token, source_rel):
            abs_path = os.path.join(self.root, *cand.split("/"))
            if os.path.isfile(abs_path):
                return cand
        # Core fallback: try the token as a direct docs/en path under core_root
        if self.core_root:
            resolved_core = _core_root_resolve(self.core_root, token)
            if resolved_core:
                return resolved_core
        return None

    def exists_anywhere(self, token: str, source_rel: str) -> bool:
        """True when token resolves to an existing file ANYWHERE under root
        (docs/en-relative, source-relative, or an implementation file such as
        `fallback/index.md` or `.agents/skills/.../SKILL.md`, AGENTS.md §1.6)."""
        token = token.strip().strip("/").removeprefix("./")
        for cand in ((token,)
                     + tuple(root + token for root in _DOC_ROOTS)
                     + (os.path.normpath(os.path.join(os.path.dirname(source_rel), token)),)):
            abs_path = os.path.join(self.root, *cand.split("/"))
            if os.path.isfile(abs_path):
                return True
        return bool(self._impl_candidates(token, source_rel))

    def _prose_hint_files(self, line: str) -> list:
        """Canonical ids mentioned on the line (bare or backticked), e.g.
        'protocol-core §Outcome-to-Transition' or '(`operator-ingress`)':
        tokens matching a first-level directory name under the docs trees
        (docs/spec/, docs/guide/, legacy docs/en/) resolve to that folder's
        index.md. Context hints only — never a missing-file signal."""
        self._ensure_corpus_indexes()
        if not self._docs_roots:
            return []
        out = []
        bare = _MD_LINK_RE.sub(" ", line)
        for tok in re.split(r"[^\w-]+", bare):
            if tok in self._docs_roots:
                for root in _DOC_ROOTS:
                    cand = f"{root}{tok}/index.md"
                    if cand not in out and os.path.isfile(
                            os.path.join(self.root, *cand.split("/"))):
                        out.append(cand)
        return out