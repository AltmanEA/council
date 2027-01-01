"""Core corpus context: documentation-tree walk and header parsing.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Host docs trees are the scanned corpus; the optional core root
(--core-root) is a second, read-only resolution space and is never
merged into the host corpus (AC-3).
"""
import os

import docmeta
import gen_manifest
from docmeta import DocMetaError, is_archived


def _core_root_resolve(core_root: str, token: str) -> str:
    """Resolve a docs reference *token* against the core root's documentation
    trees (``docs/spec/`` — Spec+Guide model — and legacy ``docs/en/``).

    Returns the relative path (e.g. ``docs/spec/foo/index.md``) if the file
    exists there, else ``None``.  Core lookups use only a direct relative path
    under a documentation root — no markdown-relative resolution, because core
    is read-only context (AC-3).
    """
    if token.startswith("docs/"):
        cands = [token]
    else:
        cands = ["docs/spec/" + token, "docs/en/" + token]
    for cand in cands:
        cand = cand.strip("/").removeprefix("./")
        abs_path = os.path.join(core_root, *cand.split("/"))
        if os.path.isfile(abs_path):
            return cand
        # Try index.md collapse: dir/index.md for a directory-style token
        if not cand.endswith("/index.md"):
            alt = cand + "/index.md"
            alt_path = os.path.join(core_root, *alt.split("/"))
            if os.path.isfile(alt_path):
                return alt
    return None


def _core_root_doc_bases(core_root: str) -> list:
    """Existing documentation bases under *core_root* (spec-first, then
    legacy en).  Empty list when neither exists."""
    bases = []
    for sub in ("spec", "en"):
        base = os.path.join(core_root, "docs", sub)
        if os.path.isdir(base):
            bases.append(base)
    return bases


class _NoDocumentationTreeError(Exception):
    """Raised when none of the expected documentation roots exist under --root.

    Handled by main() with a clean rc=2 exit and an error message (no traceback),
    per the internal-error handling contract: custom exception subclasses get
    their own stderr path that avoids traceback.print_exc.
    """


class _CorpusBase:
    """Base of the whole-corpus scan context: tree walk, header parsing,
    manifest/core-id accessors (composed with the index/resolve/sections
    mixins into ``_Corpus`` in ``corpus.py``)."""

    def __init__(self, root: str, core_root: str = None):
        self.root = root
        self.core_root = core_root     # Optional second read-only resolution space
        self.docs = []                 # relative paths, sorted, e.g. docs/en/x/index.md
        self.texts = {}                # rel -> text  (host ONLY)
        self.lines = {}                # rel -> splitlines  (host ONLY)
        self.headers = {}              # rel -> HeaderData (absent when parse failed, host only)
        self.parse_errors = {}         # rel -> DocMetaError reason  (host only)
        # Core resolution cache: rel -> text  (read-only, consult on miss from host)
        self._core_texts = {}          # rel -> text  (core docs/en files)
        self._core_headers = {}        # rel -> HeaderData  (core documents)
        self._slug_index = {}
        self._heading_index = {}    # rel -> [heading texts] (ATX only)
        self._hbold_index = {}      # rel -> [headings + bold pseudo-headings]
        self._impl_texts = {}       # root-level rel -> text (implementation files)
        self._impl_listed = False
        self._impl_files = set()
        self._heading_unique = None  # normalized -> {rel}; lazy corpus-wide index
        self._basename_unique = None  # basename -> {rel}; lazy corpus-wide index
        self._title_unique = None    # normalized -> {rel}; lazy H1 title index
        self._docs_roots = None      # first-segment directory names under docs/ trees
        self._core_doc_ids = None     # lazy-cached set of core frontmatter ids

        self._load_docs(root)
        self._load_headers()
        if core_root:
            self._load_core(core_root)

    def _load_docs(self, root: str):
        """Walk three documentation roots (missing roots silently skipped);
        pattern: gen_manifest._walk — os.path.isdir guard, empty list
        returned. Raises _NoDocumentationTreeError when none exists."""
        found_any = False
        for subdir in ("spec", "guide", "en"):
            base = os.path.join(root, "docs", subdir)
            if not os.path.isdir(base):
                continue
            found_any = True
            self._collect_docs(root, base)
        if not found_any:
            raise _NoDocumentationTreeError(
                f"no documentation tree found under {root!r} "
                f"(expected docs/spec/, docs/guide/, or docs/en/)")
        self.docs.sort()

    def _collect_docs(self, root: str, base: str):
        """Append non-archived .md paths under *base* to self.docs."""
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in sorted(filenames):
                if name.endswith(".md"):
                    abs_path = os.path.join(dirpath, name)
                    rel = os.path.relpath(abs_path, root).replace("\\", "/")
                    if is_archived(rel):
                        continue
                    self.docs.append(rel)

    def _load_headers(self):
        """Read every host doc as UTF-8 and parse its frontmatter header;
        parse failures are recorded as corpus conditions (findings later)."""
        for rel in self.docs:
            abs_path = os.path.join(self.root, *rel.split("/"))
            with open(abs_path, encoding="utf-8") as fh:  # OSError -> exit 2
                text = fh.read()
            self.texts[rel] = text
            self.lines[rel] = text.splitlines()
            try:
                self.headers[rel] = docmeta.parse_header(text, filename=rel)
            except DocMetaError as exc:
                # Corpus condition, not a validator bug: reported as finding.
                self.parse_errors[rel] = exc.reason

    def _load_core(self, core_root: str):
        """-- core root: read-only resolution space (not merged into
        self.docs). Spec+Guide model: the core corpus may live under
        docs/spec/ (dist 0.2.0 hosts) or legacy docs/en/ (pre-migration
        hosts); both bases are loaded when present."""
        bases = _core_root_doc_bases(core_root)
        if not bases:
            raise FileNotFoundError(
                f"{os.path.join(core_root, 'docs')}: no docs/spec or docs/en "
                f"directory under --core-root {core_root!r}")
        for core_base in bases:
            self._collect_core_docs(core_root, core_base)

    def _collect_core_docs(self, core_root: str, core_base: str):
        """Load every non-archived .md under *core_base* into the core
        caches; core parse errors are ignored."""
        for dirpath, dirnames, filenames in os.walk(core_base):
            dirnames.sort()
            for name in sorted(filenames):
                if name.endswith(".md"):
                    abs_path_c = os.path.join(dirpath, name)
                    rel_c = os.path.relpath(abs_path_c, core_root).replace("\\", "/")
                    if is_archived(rel_c):
                        continue
                    with open(abs_path_c, encoding="utf-8") as fh:  # OSError -> exit 2
                        ct = fh.read()
                    self._core_texts[rel_c] = ct
                    try:
                        self._core_headers[rel_c] = docmeta.parse_header(
                            ct, filename=rel_c)
                    except DocMetaError:
                        pass  # core parse errors ignored

    def manifest_ids(self) -> set:
        """ids from the generated manifest (empty when the corpus fails to parse)."""
        entries, errors = gen_manifest.build_entries(self.root)
        if errors:
            return set()
        return {e["id"] for e in entries}

    def core_doc_ids(self) -> set:
        """ids from the core corpus (read-only resolution space), derived from
        front-matter ``id`` fields of every document under <core_root>/docs/spec/
        or <core_root>/docs/en/.

        Cached on first call so repeated queries are O(1). Returns an empty
        set when ``core_root`` was not provided."""
        if self._core_doc_ids is not None:
            return self._core_doc_ids
        if self.core_root is None:
            self._core_doc_ids = set()
            return self._core_doc_ids
        ids = set()
        for hdr in self._core_headers.values():
            try:
                iid = hdr.fields["id"]
            except KeyError:
                continue
            if isinstance(iid, str) and iid:
                ids.add(iid)
        self._core_doc_ids = ids
        return self._core_doc_ids