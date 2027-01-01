"""Composition of the whole-corpus scan context ``_Corpus``.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. The class composes the base (tree walk, headers) with the
index, resolve and §Name mixins; every original method stays a real
class attribute with identical names and semantics.
"""
from .constants import _FENCE_RE, _HTML_COMMENT_RE
from .corpus_base import (_CorpusBase, _NoDocumentationTreeError,
                          _core_root_resolve, _core_root_doc_bases)
from .corpus_indexes import _CorpusIndexesMixin
from .corpus_resolve import _CorpusResolveMixin
from .corpus_sections import _CorpusSectionsMixin


def _visible_lines(lines: list) -> list:
    """(index, line) pairs outside fenced code blocks and HTML comments."""
    out = []
    in_fence = False
    in_comment = False
    for i, line in enumerate(lines):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        text = line
        if in_comment:
            if "-->" in text:
                text = text.split("-->", 1)[1]
                in_comment = False
            else:
                continue
        text = _HTML_COMMENT_RE.sub("", text)
        if "<!--" in text:
            text = text.split("<!--", 1)[0]
            in_comment = True
        out.append((i, text))
    return out


class _Corpus(_CorpusBase, _CorpusIndexesMixin, _CorpusResolveMixin,
              _CorpusSectionsMixin):
    """Whole-corpus scan context: files, parsed headers, heading indexes."""