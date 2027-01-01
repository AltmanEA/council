# Layer 2 — External Interfaces / Adapters
<!-- @id: D-VTXDCEYHC3 | @annotation: Layer 2 external-interface contract: MCP stdio transport, input validation, error localization, adapter placement | @version: 1 | @status: draft | @changelog: applied b-b-1-d-vtxdceyhc3 -->

id: planned-architecture-layer-2
Version: 0.5.1
Status: draft
Abstraction: protocol
references: [documenter-service]
allow_non_index_paths: true
changelog-path: CHANGELOGS/planned-architecture.changes.md

---

## Purpose
<!-- @id: E-GNJHHS9H8Z | @annotation: Human-facing interfaces translating external requests into Layer 1 calls; no protocol logic, no LLM invocation -->

All external-facing interfaces between human operators and the internal layers. Layer 2 translates external requests into Layer 1 calls; it contains no protocol logic and no LLM invocation. MVP ships one transport — MCP stdio. CLI and REST remain deferred adapters over the same library functions.

## Transport (MVP: MCP stdio)
<!-- @id: E-56GQDF430X | @annotation: Operator Ingress MCP tools: validate, authenticate, call Layer 1; CLI and REST deferred adapters over the same library -->

The Operator Ingress exposes MCP tools through which the operator interacts with the Council runtime. Each tool validates its input, authenticates the caller, and calls Layer 1. No tool calls Layer 0 directly. Tool names and capabilities reflect current MCP registrations; see workspace configuration.

## Structured Input Validation
<!-- @id: E-JY5QCZPM4V | @annotation: Pydantic ingress gates: forbid-unknown fields, deep-nesting bound, graceful structured validation errors -->

Pydantic models at ingress gate validating before any data reaches Layer 0. Complementary, not substitutive of Layer 0 checks.

### Schema versioning (ADR-005)
<!-- @id: E-V20GR8YF3F | @annotation: EXTERNAL MAPPER reserved for future use: no migration at MVP; schema_version field forward-compatible only, single-level steps when implemented -->

EXTERNAL MAPPER — RESERVED FOR FUTURE USE. The external mapper file `schema_versions.json` and its migration chain will NOT ship at MVP. This section exists solely to document what was decided: no migration capability at MVP; the `schema_version` field in Service Contract schemas exists for future additions only. When migration is later implemented, it will support single-level (old→next) transformation steps only, requiring PR approval for any changes.

Validation rules enforced:

- `ConfigDict(extra="forbid")` — unknown fields rejected, not silently absorbed
- Deep-nesting protection (~32 levels max) to prevent pathological input crashes
- Graceful degradation — any validation error produces structured operator-friendly response, never stack trace leaked

## Error Localization (ADR-003)
<!-- @id: E-Z3YD491BVJ | @annotation: Deterministic code-to-message lookup with dual technical + localized records; no LLM generation -->

Deterministic lookup table mapping error codes to localized messages. No LLM generation. Dual-output error records: technical (raw debug context) + localized (operator-facing).

### Error code taxonomy
<!-- @id: E-4MBFP9BGWH | @annotation: Domain-prefix table (VAL/PROT/MODEL/IO/CONFIG/AUTH), verbosity levels, PR gate pairing every code with a localization -->

| Prefix | Domain | Examples |
|--------|--------|----------|
| VAL. | Validation failures | schema mismatch, missing required field |
| PROT. | Protocol violations | consensus computation error, phase transition failure |
| MODEL. | LLM provider issues | rate limit, auth failure, timeout |
| IO. | Filesystem/persistence | write failure, read corruption |
| CONFIG. | Configuration errors | missing API key, invalid scenario |
| AUTH. | Authentication/authorization failures | expired credential, invalid signature, unrecognized caller, revoked credential |

Operator-configurable verbosity level: minimal (highly summarized), balanced (default), full (actionable technical details included).

Codified gate enforcement: every new error code requires PR adding both code entry and localization entry simultaneously. CI check fails if new code exists without corresponding localization.

## Operator Ingress
<!-- @id: E-NRWC48BC6Q | @annotation: Adapter-not-orchestrator rule; verbs, identity, pre_check gate delegated to the Operator Ingress spec; stop-and-resume escalation -->

Operator Ingress is an adapter, not an orchestrator. It authenticates the caller, validates the request, and calls Layer 1. Operator verbs, identity classes, escalation delivery, and the `pre_check` gate are specified in the Operator Ingress & Escalation specification. Escalation is stop-and-resume: the session is durable, and the operator resolves it in a later invocation.

## Typer CLI (deferred to Phase 2)
<!-- @id: E-5C184J4SHX | @annotation: Deferred local-first CLI sharing library functions with MCP tools; stream separation and argument sanitization -->

Local-first scriptable interface. One of multiple transport adapters sharing same underlying library functions as MCP tools.

- Tab-completion, auto-generated help
- `--no-color` flag (also responds to NO_COLOR env var)
- `--output json/yaml` mode for programmatic consumption
- stdout/stderr separation: structured result on stdout, progress/warnings/errors on stderr
- Argument sanitization pass-through after Pydantic validation

## Moved to Layer 1
<!-- @id: E-EPXN0RDT8F | @annotation: Control-plane concerns excluded from Layer 2: scenario loading, SIMPLE/COMPLEX classification, checkpoint/resume -->

The following are control-plane concerns and belong to Layer 1, not Layer 2:

- Scenario matching and loading (`ScenarioLoader`).
- Quick-review SIMPLE/COMPLEX classification (deferred; the upgrade hook is reserved in the phase state machine).
- Checkpoint/resume and session persistence.

## Supporting Services
<!-- @id: E-QF62RR4DMX | @annotation: Documenter as a supporting service (skill + tools/, no MCP interface); pointer to operator-ingress spec -->

Documenter is not a Layer 2 component. It is a Supporting service: the Documentation Worker skill plus deterministic tools under `tools/`. It is invoked by the primary agent through the skill; there is no MCP interface and no Layer 1 execution port. Full specification: `../documenter-service/index.md`; placement: `../index.md`. See: `../archive/operator-ingress/index.md` (SUPERSEDED, archived).

## Cross-References
<!-- @id: E-20R8H26FZJ | @annotation: Pointers to the layer model, Layer 0/1 contracts, and the Documenter spec -->

- `../index.md` — layer model and dependency rules
- `layer-0.md` — protocol enforcement interface
- `layer-1.md` — execution runtime and Layer 1 execution ports
- `../documenter-service/index.md` — Documenter specification
