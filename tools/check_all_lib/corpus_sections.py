"""Corpus mixins: rule-4 §Name reference resolution.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Token matching, same-line file detection and the resolver
cascade (bound file -> line-named files -> prose hints -> corpus-wide
heading index) live here; severity matrix and exact message wording are
behavior, copied verbatim from the pre-split monolith.
"""
import re

import tests_helpers

from .finding import _finding
from .constants import (_SECTION_TOK_RE, _SECTION_REF_RE, _BACKTICK_TOKEN_RE,
                        _SAMELINE_PATH_RE, _MD_LINK_RE, _GENERIC_MD_NAMES)


class _CorpusSectionsMixin:
    """§Name token matching and per-line section findings."""

    @staticmethod
    def _hit_tokens(text: str) -> list:
        """Comparison tokens for a heading/label/§Name: camelCase split, then
        lowercase word tokens with section numbers dropped ('2. Policy File'
        -> policy, file; 'SessionManifest' -> session, manifest) so joined
        and spaced spellings match each other."""
        spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
        toks = re.split(r"[^a-z0-9]+", spaced.lower())
        toks = [t for t in toks if t and not re.fullmatch(r"\d+(?:\.\d+)*", t)]
        return toks

    @staticmethod
    def _tokens_contain(short: list, long: list) -> bool:
        """True when `short` occurs in `long` as a contiguous token run."""
        n = len(short)
        if n == 0 or n > len(long):
            return False
        return any(long[i:i + n] == short for i in range(len(long) - n + 1))

    @classmethod
    def _name_hit(cls, raw: str, texts: list) -> bool:
        """True when raw resolves against heading/bold texts at token
        boundaries, in either direction as a contiguous run:
          * a heading occurs inside raw — trailing prose does not cause
            spurious misses (`§Field Reference in ...` hits 'Field Reference');
          * raw occurs inside a heading — the reference abbreviates it
            (`§Session` hits 'Session workspace convention',
            §Zero hits 'Zero silent defaults policy (ADR-002)');
          * slug equality either way;
          * numeric section match (§4.2 / §5 against numbered headings like
            `5. Resolved Conflicts`) — matters for numbered implementation
            files (AGENTS.md §1.7) and numbered specs (mvp-contract §5)."""
        rest = raw.strip()
        if not rest:
            return True  # nothing to match: conservative pass
        ntoks = cls._hit_tokens(rest)
        for h in texts:
            if cls._heading_hit(h, rest, ntoks):
                return True
        m = re.match(r"(\d+(?:\.\d+)*)", rest)
        if m:
            num = m.group(1)
            for h in texts:
                hm = re.match(r"\s*(\d+(?:\.\d+)*)[.)]?\s", h)
                if hm and hm.group(1) == num:
                    return True
        return False

    @classmethod
    def _heading_hit(cls, h: str, rest: str, ntoks: list) -> bool:
        """Token/slug match of one heading text *h* against the raw §Name
        *rest* and its precomputed tokens *ntoks* (contiguous runs, either
        direction, or slug equality)."""
        h_clean = h.strip().strip("*_`")
        if not h_clean:
            return False
        htks = cls._hit_tokens(h_clean)
        if not htks or not ntoks:
            return False
        return (cls._tokens_contain(htks, ntoks)
                or cls._tokens_contain(ntoks, htks)
                or tests_helpers.slugify(h_clean) == tests_helpers.slugify(rest))

    def _bound_file_before(self, line: str, pos: int):
        """Token of the *.md file immediately preceding line[pos] (only
        backticks/punctuation/spaces/parens in between), or None. Used to
        distinguish 'file.md ..., §Name' (the § targets that file) from a
        line that merely mentions some file elsewhere."""
        m = re.search(r"([\w./-]+\.md)[`\s,;:()]*$", line[:pos])
        return m.group(1) if m else None

    def _ref_files_for_line(self, line: str, rel: str):
        """Same-line file detection for §Name context.

        Returns (named_files, impl_named):
          * named_files — resolvable docs-tree paths named on the line (paths
            with or without backticks, bare `<file>.md` included, trailing
            punctuation stripped, bare generic names like `index.md` skipped
            — a `<dir>/index.md` token carries targeting and is kept);
          * impl_named — resolvable implementation files (AGENTS.md,
            fallback/, .agents/) named on the line.
        """
        named, impl_named = [], []
        stripped_line = line.replace("`", "")
        tokens = []
        for m in _MD_LINK_RE.finditer(line):
            tokens.append(m.group(1).partition("#")[0])
        for m in _BACKTICK_TOKEN_RE.finditer(line):
            tokens.append(m.group(1))
        for m in _SAMELINE_PATH_RE.finditer(stripped_line):
            tokens.append(m.group(1))
        for tok in tokens:
            cleaned = tok.strip().strip("/").strip("`").rstrip(",.;:!?")
            cleaned = cleaned.rstrip(".,;:")
            if not cleaned.lower().endswith(".md"):
                continue
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", cleaned):
                continue  # external scheme (http:, mailto:)
            if ("/" not in cleaned
                    and cleaned.rsplit("/", 1)[-1] in _GENERIC_MD_NAMES):
                # bare `index.md` carries no targeting information; a
                # `<dir>/index.md` token does (canonical identifier form)
                # and must enter the named context
                continue
            self._register_ref_token(cleaned, rel, named, impl_named)
        return named, impl_named

    def _register_ref_token(self, tok: str, rel: str, named: list,
                            impl_named: list):
        """Append *tok* to *named* when it resolves as a docs file, else to
        *impl_named* when it resolves as an implementation file (first
        candidate only); external/generic names are pre-filtered."""
        resolved = self.resolve_file(tok, rel)
        if resolved:
            if resolved not in named:
                named.append(resolved)
            return
        impl = self._impl_candidates(tok, rel)
        if impl and impl[0] not in impl_named:
            impl_named.append(impl[0])

    @staticmethod
    def _section_name(raw_after: str):
        """§Name to match: conservative token grammar (leading uppercase/digit
        token plus following Capitalized or dotted-numeric tokens) with
        punctuation-stopped continuation — 'Hash Store. ADR-010' stops at
        'Hash Store'. Returns None when nothing extractable (lowercase prose,
        e.g. '§ above') — such references pass conservatively."""
        tm = _SECTION_TOK_RE.match(raw_after.lstrip())
        if not tm:
            return None
        matched = tm.group(0)
        keep = []
        for part in re.split(r"([ \t]+)", matched):
            if part.strip() and re.search(r"[.,;:!?]$", part):
                keep.append(part.rstrip(".,;:!?"))
                break
            keep.append(part)
        name = "".join(keep).strip()
        return name or None

    def _match_name(self, name: str) -> set:
        """Corpus-wide files whose heading/bold pseudo-heading/H1 title
        contains the name's tokens as a contiguous run, or is itself
        contained in them ('Configuration Guide' -> 'Documenter
        Configuration Guide'; 'Zero' -> 'Zero silent defaults policy')."""
        self._ensure_corpus_indexes()
        ntoks = self._hit_tokens(name)
        if not ntoks:
            return set()
        files = set()
        for index in (self._heading_unique, self._title_unique):
            for k, fs in index.items():
                ktks = k.split()
                if (self._tokens_contain(ntoks, ktks)
                        or self._tokens_contain(ktks, ntoks)):
                    files |= fs
        return files

    def section_findings(self, rel: str, idx: int, line: str) -> list:
        """rule-4 §Name references for one line (resolver contract, see the
        rule-4 resolver-posture note in the module docstring):

        (b) the *.md token immediately preceding the § (only backticks,
            punctuation and spaces in between) binds as the target file:
            hit (headings + bold pseudo-headings) passes, miss is
            broken-anchor HIGH;
        (d) bound/line-named implementation file (AGENTS.md, fallback/,
            .agents/; AGENTS.md §1.6) -> hit passes, miss is LOW (never
            medium/high — out of manifest scope);
        (c) unbound: containing file + canonical-id prose hints first, then
            any *.md token mentioned elsewhere on the line; then a
            corpus-wide heading index — a non-empty match passes, multiple
            matches also yield LOW ambiguous-section-reference with
            candidates (max 3); zero matches yield medium
            unresolved-reference (the signal worth keeping).

        Numeric §Names (§7.3, §2.2.3) resolve only against numbered headings
        in the candidate context; unresolved numerics are LOW
        (implementation-style references, e.g. AGENTS.md conventions quoted
        in prose)."""
        out = []
        named, impl_named = self._ref_files_for_line(line, rel)
        prose = self._prose_hint_files(line)
        for m in _SECTION_REF_RE.finditer(line):
            name = self._section_name(line[m.end():])
            if name is None:
                continue  # nothing extractable: conservative pass
            bound = self._bound_file_before(line, m.start())
            handled, finding = self._bound_ref_finding(name, bound, rel, idx)
            if handled:
                if finding is not None:
                    out.append(finding)
                continue
            cand = prose + [rel] + named + impl_named
            if any(self._name_hit(name, self.heading_and_bold_texts(c))
                   for c in cand):
                continue
            if bool(re.fullmatch(r"\d+(?:\.\d+)*", name)):
                out.append(_finding(
                    "unresolved-reference", "low", rel,
                    f"rule-4 cross-ref-anchors: numeric §{name} on line {idx + 1} "
                    f"matched no numbered heading in "
                    f"{', '.join(dict.fromkeys(cand))}; numeric section "
                    f"references are implementation-style, reported LOW"))
                continue
            out.extend(self._corpuswide_ref_findings(name, cand, rel, idx))
        return out

    def _bound_ref_finding(self, name: str, bound, rel: str, idx: int):
        """(handled, finding) for a §-reference bound to the preceding *.md
        *bound* (only backticks/punctuation/spaces between). *handled* is
        True when the bound target decides the outcome (hit passes with
        finding None; docs-file miss is broken-anchor HIGH;
        implementation-file hit passes, miss is LOW — AGENTS.md §1.6: out
        of manifest scope); *handled* is False when *bound* is absent or
        resolves to nothing, so the unbound cascade runs (original control
        flow)."""
        if bound is None:
            return False, None
        target = self.resolve_file(bound, rel)
        if target:
            if self._name_hit(name, self.heading_and_bold_texts(target)):
                return True, None
            return True, _finding(
                "broken-anchor", "high", rel,
                f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} "
                f"not found among headings of bound same-line file "
                f"{target!r}")
        impl = self._impl_candidates(bound, rel)
        if impl:
            if self._name_hit(name, self.heading_and_bold_texts(impl[0])):
                return True, None
            return True, _finding(
                "broken-anchor", "low", rel,
                f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} "
                f"not found in implementation file {impl[0]} (AGENTS.md "
                f"§1.6: out of manifest scope, LOW by contract)")
        return False, None

    def _corpuswide_ref_findings(self, name: str, cand: list, rel: str,
                                 idx: int) -> list:
        """Corpus-wide heading-index outcome for an unmatched §Name: unique
        match passes; multiple matches yield LOW
        ambiguous-section-reference (max 3 candidates shown); zero matches
        yield medium unresolved-reference (the signal worth keeping)."""
        matches = sorted(self._match_name(name))
        if len(matches) == 1:
            return []  # corpus-wide unique heading: resolve there, PASS
        if matches:
            shown = ", ".join(matches[:3])
            extra = "" if len(matches) <= 3 else " (+more)"
            return [_finding(
                "ambiguous-section-reference", "low", rel,
                f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} is "
                f"ambiguous — matched in {shown}{extra}; no file bound to "
                f"the reference on the line")]
        return [_finding(
            "unresolved-reference", "medium", rel,
            f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} matched no "
            f"heading corpus-wide (no file bound on the reference line); "
            f"unresolvable context is reported at medium (false positives "
            f"acceptable per design)")]