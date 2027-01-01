"""Corpus mixins: heading indexes and implementation-file registry.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Slug/anchor indexes, bold pseudo-heading indexes and the lazy
corpus-wide indexes are cached per instance.
"""
import os

import tests_helpers

from .constants import _BOLD_LEAD_RE


class _CorpusIndexesMixin:
    """Lazy heading/anchor indexes and implementation-file registry."""

    def slugs(self, rel: str) -> set:
        if rel not in self._slug_index:
            self._slug_index[rel] = {
                tests_helpers.slugify(t)
                for t in tests_helpers.heading_texts(self.lines.get(rel, []))
            }
        return self._slug_index[rel]

    def _file_lines(self, rel: str):
        """splitlines for a docs/en file or an implementation file (cached)."""
        if rel in self.lines:
            return self.lines[rel]
        text = self._impl_texts.get(rel)
        if text is None:
            abs_path = os.path.join(self.root, *rel.split("/"))
            if not os.path.isfile(abs_path):
                return None
            with open(abs_path, encoding="utf-8") as fh:  # OSError -> exit 2
                text = fh.read()
            self._impl_texts[rel] = text
        return text.splitlines()

    def heading_and_bold_texts(self, rel: str) -> list:
        """ATX headings plus bold pseudo-headings (`**Name:**` lead-ins).

        Used for §Name resolution: corpus documents use bold run-in leads as
        de-facto section markers (§Failure semantics, §Pre-audit gate), so
        matching them avoids false unresolved-reference noise. Slug/anchor
        checks keep using ATX headings only (slugs()).
        """
        if rel not in self._hbold_index:
            lines = self._file_lines(rel)
            texts = tests_helpers.heading_texts(lines) if lines else []
            in_fence = False
            for _i, line in enumerate(lines or []):
                stripped = line.strip()
                if stripped.startswith("```") or stripped.startswith("~~~"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                for bm in _BOLD_LEAD_RE.finditer(line):
                    label = bm.group(1).strip()
                    if label:
                        texts.append(label)
            self._hbold_index[rel] = texts
        return self._hbold_index[rel]

    def _ensure_corpus_indexes(self):
        """Lazy corpus-wide indexes: token-normalized heading text -> files,
        basename -> files, H1 title -> files, and the set of first-segment
        directory names under docs/en (for prose hints like 'operator-ingress')."""
        if self._heading_unique is not None:
            return
        self._heading_unique = {}
        self._basename_unique = {}
        self._title_unique = {}
        self._docs_roots = set()
        for rel in self.docs:
            base = rel.rsplit("/", 1)[-1]
            self._basename_unique.setdefault(base, set()).add(rel)
            seg = rel.split("/")
            if len(seg) > 2:
                self._docs_roots.add(seg[2])
            for h in self.heading_and_bold_texts(rel):
                key = " ".join(self._hit_tokens(h.strip().strip("*_`")))
                if key:
                    self._heading_unique.setdefault(key, set()).add(rel)
            for line in self.lines[rel][:3]:
                if line.startswith("# "):
                    key = " ".join(self._hit_tokens(line[2:].strip()))
                    if key:
                        self._title_unique.setdefault(key, set()).add(rel)
                    break

    def is_implementation_file(self, rel: str) -> bool:
        """True for operational .md files outside docs/en that §refs point at:
        root-level files (AGENTS.md), fallback/, .agents/ (AGENTS.md §1.6).
        These are out of manifest scope: their §ref findings are LOW at most."""
        self._ensure_impl_files()
        return rel in self._impl_files

    def _ensure_impl_files(self):
        """Lazy list of implementation-file .md paths (AGENTS.md §1.6 roots):
        repository-root *.md plus everything under fallback/ and .agents/."""
        if self._impl_listed:
            return
        self._impl_listed = True
        self._impl_files = set()
        for name in sorted(os.listdir(self.root)):
            if name.endswith(".md") and os.path.isfile(
                    os.path.join(self.root, name)):
                self._impl_files.add(name)
        for sub in ("fallback", ".agents"):
            base = os.path.join(self.root, sub)
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames.sort()
                for name in sorted(filenames):
                    if name.endswith(".md"):
                        abs_path = os.path.join(dirpath, name)
                        rel = os.path.relpath(abs_path, self.root).replace("\\", "/")
                        self._impl_files.add(rel)