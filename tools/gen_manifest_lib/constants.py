"""Public constants of the ``manifest`` module, byte-frozen.

``GEN_PREAMBLE`` and ``GEN_MARKER`` are exact pre-pilot strings preserved
verbatim by the re-layout; any change is a separate ``contract-change``.
"""

#: Verbatim preamble comment block of the current docs-manifest.yaml
#: (lines 1-9, including the trailing blank separator line 9).
GEN_PREAMBLE = (
    "# Documentation Manifest\n"
    "# Single source of truth for project documentation layout.\n"
    "#\n"
    "# Layout: specs under docs/spec/ (English), guides under docs/guide/ "
    "(Russian).\n"
    "# Legacy translations may still exist under docs/en/ during migration;\n"
    "# these are treated as spec-level documents.\n"
    "# Each entry carries a `type` field (spec / guide) derived from its tree.\n"
    "# Schema change v0.2: has_translation changed from bare filename to relative path\n"
    "# to support separated language directories (ru-restructure consensus, 2026-11-10).\n"
    "# Schema change v0.3: entries carry changelog-path when the frontmatter\n"
    "# declares it (fix plan sess-documenter-fixes, 2026-11-14, decision A).\n"
    "# Schema change v0.4: dual-tree layout (docs/spec / docs/guide) with\n"
    "# per-entry `type` field and `spec_refs` on guide entries (M1 spec-guide redesign).\n"
    "\n"
)

GEN_MARKER = "# GENERATED — DO NOT EDIT (sole writer: tools/gen_manifest.py; see documentation-rules §2.2)\n"