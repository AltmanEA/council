#!/usr/bin/env python3
"""boundary_check.py — deterministic boundary script for the decomposition layer (D3-D4).

Subcommands:
  check --root DIR --manifest PATH
      Validate the manifest (fields, path rules, disjoint ownership, facade inside
      code_paths, contract sections, dependency DAG) and scan owned .py files:
      AST import check (facade-only cross-module imports, declared depends_on
      edges) and dynamic-import grep ban (importlib, __import__, exec).
  ownership --root DIR --manifest PATH --module ID [--worktree DIR] [--changed PATH]...
      Changed paths (git diff HEAD + untracked in --worktree, and/or --changed)
      must lie inside the module's owned code/test paths.
  contract --root DIR --task FILE
      Verify every `contract: <path>@<sha256>` field in target-task.md against
      the file hash; the same command runs at the Pre-gate and before merge.

Pure read-only check; stdlib + PyYAML. Exactly one JSON line on stdout.
Exit 0 = pass, 1 = boundary violation, 2 = usage or I/O error.
Paths come from the manifest and CLI arguments; no project path is hardcoded.
"""
import argparse
import ast
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys

SCRIPT_VERSION = "1.0.0"
REQUIRED_FIELDS = (
    "id", "responsibility", "facade", "code_paths", "test_paths",
    "depends_on", "contract",
)
DYNAMIC_RE = re.compile(r"\b(?:importlib|__import__|exec)\b")
CONTRACT_FIELD_RE = re.compile(r"^\s*(?:[-*]\s+)?contract:\s*(.+?)\s*$")
PIN_RE = re.compile(r"^(\S+)@([0-9a-f]{64})$")
DRIVE_RE = re.compile(r"^[A-Za-z]:")


class UsageError(Exception):
    """CLI/usage problem (exit 2)."""


class CheckError(Exception):
    """I/O or parse problem that prevents evaluation (exit 2)."""


def _posix_rel(raw):
    """Validate and normalize a project-root-relative POSIX path. Raises ValueError."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("empty path")
    if "\\" in raw:
        raise ValueError("backslash separator")
    if raw.startswith("/") or DRIVE_RE.match(raw):
        raise ValueError("absolute path")
    stripped = raw.rstrip("/")
    if not stripped:
        raise ValueError("empty path")
    parts = stripped.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            raise ValueError(f"illegal path segment: {part!r}")
    return "/".join(parts)


def _under(path, prefix):
    """True when project-relative `path` lies at or below `prefix`."""
    p = prefix.rstrip("/")
    return path == p or path.startswith(p + "/")


def _overlap(p1, p2):
    return p1 == p2 or p1.startswith(p2 + "/") or p2.startswith(p1 + "/")


def _root_abs(root):
    root_abs = os.path.abspath(root)
    if not os.path.isdir(root_abs):
        raise CheckError(f"project root not found: {root}")
    return root_abs


def _load_yaml(path):
    try:
        import yaml  # PyYAML is present in the tools environment
    except ImportError as exc:  # pragma: no cover
        raise CheckError(f"PyYAML is required to read the manifest: {exc}")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except FileNotFoundError:
        raise CheckError(f"manifest not found: {path}")
    except OSError as exc:
        raise CheckError(f"cannot read manifest: {exc}")
    except Exception as exc:  # yaml.YAMLError and friends
        raise CheckError(f"manifest is not valid YAML: {exc}")


def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        raise CheckError(f"cannot read {path}: {exc}")


def _validate_manifest(data, root_abs):
    """Validate manifest structure/paths/DAG/contract refs.

    Returns (modules, shared_paths, violations). `modules` are dicts with
    normalized paths; invalid modules are still included where possible so
    overlap checks see them, but DAG/ownership use valid unique entries.
    """
    violations = []
    modules = []
    shared_paths = []

    if not isinstance(data, dict):
        return modules, shared_paths, ["manifest-error: top level must be a mapping"]

    shared_raw = data.get("shared_paths", [])
    if shared_raw is None:
        shared_raw = []
    if not isinstance(shared_raw, list):
        violations.append("manifest-error: shared_paths must be a list")
        shared_raw = []
    for idx, raw in enumerate(shared_raw):
        try:
            shared_paths.append(_posix_rel(raw))
        except ValueError as exc:
            violations.append(f"invalid-path: shared_paths[{idx}]: {raw!r} ({exc})")

    modules_raw = data.get("modules")
    if not isinstance(modules_raw, list) or not modules_raw:
        violations.append("manifest-error: modules must be a non-empty list")
        return modules, shared_paths, violations

    seen_ids = set()
    for idx, item in enumerate(modules_raw):
        if not isinstance(item, dict):
            violations.append(f"manifest-error: modules[{idx}] must be a mapping")
            continue
        mid = item.get("id")
        for field in REQUIRED_FIELDS:
            if field not in item:
                violations.append(f"manifest-field: module[{idx}] missing required field '{field}'")
        if not isinstance(mid, str) or not mid.strip():
            violations.append(f"manifest-field: modules[{idx}].id must be a non-empty string")
            continue
        mid = mid.strip()
        if mid in seen_ids:
            violations.append(f"manifest-duplicate-id: {mid}")
        seen_ids.add(mid)

        responsibility = item.get("responsibility")
        if not isinstance(responsibility, str) or not responsibility.strip():
            violations.append(f"manifest-field: module '{mid}' responsibility must be a non-empty string")

        code_paths = _validate_path_list(item.get("code_paths"), mid, "code_paths", violations)
        test_paths = _validate_path_list(item.get("test_paths"), mid, "test_paths", violations)

        facade_raw = item.get("facade")
        facade = None
        if not isinstance(facade_raw, str):
            violations.append(f"manifest-field: module '{mid}' facade must be a string")
        else:
            try:
                facade = _posix_rel(facade_raw)
            except ValueError as exc:
                violations.append(f"invalid-path: {mid}.facade: {facade_raw!r} ({exc})")

        depends_raw = item.get("depends_on", [])
        depends_on = []
        if not isinstance(depends_raw, list):
            violations.append(f"manifest-field: module '{mid}' depends_on must be a list")
        else:
            for dep in depends_raw:
                if not isinstance(dep, str) or not dep.strip():
                    violations.append(f"manifest-field: module '{mid}' depends_on entries must be non-empty strings")
                else:
                    depends_on.append(dep.strip())

        contract_ref = item.get("contract")
        if not isinstance(contract_ref, str) or not contract_ref.strip():
            violations.append(f"manifest-field: module '{mid}' contract must be a non-empty string")
            contract_ref = None

        if facade is not None and not any(_under(facade, p) for p in code_paths):
            violations.append(f"facade-outside-code-paths: {mid}: {facade}")
        if code_paths or test_paths or facade is not None:
            # empty code/test lists are already manifest-field violations
            pass

        modules.append({
            "id": mid,
            "responsibility": responsibility,
            "facade": facade,
            "code_paths": code_paths,
            "test_paths": test_paths,
            "depends_on": depends_on,
            "contract": contract_ref.strip() if isinstance(contract_ref, str) else None,
        })

    # Disjoint ownership across modules (code + test paths) and shared paths.
    owners = []
    for m in modules:
        for p in m["code_paths"] + m["test_paths"]:
            owners.append((m["id"], p))
    for i in range(len(owners)):
        id1, p1 = owners[i]
        for j in range(i + 1, len(owners)):
            id2, p2 = owners[j]
            if id1 != id2 and _overlap(p1, p2):
                violations.append(f"path-overlap: {id1}:{p1} vs {id2}:{p2}")
    for sp in shared_paths:
        for mid, p in owners:
            if _overlap(sp, p):
                violations.append(f"path-overlap: shared:{sp} vs {mid}:{p}")

    # DAG rules.
    unique = {}
    for m in modules:
        unique.setdefault(m["id"], m)
    for mid in sorted(unique):
        for dep in unique[mid]["depends_on"]:
            if dep == mid:
                violations.append(f"dag-self-dependency: {mid}")
            elif dep not in unique:
                violations.append(f"dag-unknown-dependency: {mid} -> {dep}")

    def dfs(node, state, stack):
        state[node] = 1
        stack.append(node)
        for dep in sorted(unique[node]["depends_on"]):
            if dep == node or dep not in unique:
                continue
            if state.get(dep, 0) == 0:
                dfs(dep, state, stack)
            elif state.get(dep) == 1:
                cycle = stack[stack.index(dep):] + [dep]
                violations.append("dag-cycle: " + " -> ".join(cycle))
        stack.pop()
        state[node] = 2

    state = {}
    for mid in sorted(unique):
        if state.get(mid, 0) == 0:
            dfs(mid, state, [])

    # Contract references: file exists and the module heading exists.
    file_cache = {}
    for m in modules:
        ref = m["contract"]
        if not ref:
            continue
        if "#" not in ref:
            violations.append(f"contract-ref-invalid: {m['id']}: {ref}")
            continue
        cpath_raw, section = ref.split("#", 1)
        if not section.strip():
            violations.append(f"contract-ref-invalid: {m['id']}: {ref}")
            continue
        section = section.strip()
        try:
            cpath = _posix_rel(cpath_raw)
        except ValueError as exc:
            violations.append(f"invalid-path: {m['id']}.contract: {ref} ({exc})")
            continue
        target = os.path.join(root_abs, *cpath.split("/"))
        if target not in file_cache:
            file_cache[target] = _read_text(target) if os.path.isfile(target) else None
        text = file_cache[target]
        if text is None:
            violations.append(f"contract-file-missing: {cpath}")
            continue
        headings = {line.rstrip() for line in text.splitlines()}
        if f"## {section}" not in headings:
            violations.append(f"contract-section-missing: {cpath}#{section}")

    # Deduplicate while preserving deterministic sorted order.
    return modules, shared_paths, sorted(set(violations))


def _validate_path_list(raw, mid, field, violations):
    paths = []
    if not isinstance(raw, list) or not raw:
        violations.append(f"manifest-field: module '{mid}' {field} must be a non-empty list")
        return paths
    for idx, value in enumerate(raw):
        try:
            paths.append(_posix_rel(value))
        except ValueError as exc:
            violations.append(f"invalid-path: {mid}.{field}[{idx}]: {value!r} ({exc})")
    return paths


def _owner_of(rel_path, modules):
    """Return the module owning `rel_path` (longest matching prefix), or None."""
    best = None
    best_len = -1
    for m in modules:
        for prefix in m["code_paths"] + m["test_paths"]:
            if _under(rel_path, prefix) and len(prefix) > best_len:
                best = m["id"]
                best_len = len(prefix)
    return best


def _module_by_id(modules, mid):
    for m in modules:
        if m["id"] == mid:
            return m
    return None


def _list_py_files(root_abs, prefixes):
    found = set()
    for pref in prefixes:
        base = os.path.join(root_abs, *pref.split("/"))
        if os.path.isfile(base):
            if pref.endswith(".py"):
                found.add(pref)
            continue
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for name in sorted(filenames):
                if not name.endswith(".py"):
                    continue
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root_abs).replace(os.sep, "/")
                found.add(rel)
    return sorted(found)


def _exists_in(root_abs, rel):
    return os.path.isfile(os.path.join(root_abs, *rel.split("/")))


def _resolve_targets(node, importer_rel, root_abs):
    """Resolve an Import/ImportFrom AST node to project-relative target paths."""
    targets = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            base = alias.name.replace(".", "/")
            cands = [base + ".py", base + "/__init__.py"]
            existing = [p for p in cands if _exists_in(root_abs, p)]
            targets.extend(existing if existing else [cands[0]])
        return targets

    if not isinstance(node, ast.ImportFrom):
        return targets
    level = node.level or 0
    if level == 0:
        base_parts = (node.module or "").split(".") if node.module else []
    else:
        dir_parts = importer_rel.split("/")[:-1]
        up = level - 1
        if up > len(dir_parts):
            return targets
        base_parts = dir_parts[:len(dir_parts) - up] if up else list(dir_parts)
        if node.module:
            base_parts = base_parts + node.module.split(".")
        base_parts = [p for p in base_parts if p]

    base_rel = "/".join(base_parts)
    if base_rel:
        cands = [base_rel + ".py", base_rel + "/__init__.py"]
        existing = [p for p in cands if _exists_in(root_abs, p)]
        targets.extend(existing if existing else [cands[0]])
    for alias in node.names:
        if alias.name == "*":
            continue
        sub = (base_rel + "/" + alias.name) if base_rel else alias.name
        sub_cands = [sub + ".py", sub + "/__init__.py"]
        for p in sub_cands:
            if _exists_in(root_abs, p):
                targets.append(p)
    return targets


def _check_imports_and_dynamic(root_abs, modules):
    violations = []
    for m in modules:
        pass  # modules may repeat ids on malformed manifests; owner lookup still works
    files = set()
    for m in modules:
        for f in _list_py_files(root_abs, m["code_paths"] + m["test_paths"]):
            files.add(f)
    for rel in sorted(files):
        importer = _owner_of(rel, modules)
        if importer is None:
            continue
        full = os.path.join(root_abs, *rel.split("/"))
        source = _read_text(full)
        # Dynamic-import grep ban (patterns owned by D4).
        for lineno, line in enumerate(source.splitlines(), 1):
            for match in DYNAMIC_RE.finditer(line):
                violations.append(f"dynamic-import: {rel}:{lineno}: {match.group(0)}")
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as exc:
            violations.append(f"ast-parse-error: {rel}: {exc.msg}")
            continue
        importer_mod = _module_by_id(modules, importer)
        if importer_mod is None:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            for target in _resolve_targets(node, rel, root_abs):
                target = target.lstrip("./")
                owner = _owner_of(target, modules)
                if owner is None or owner == importer:
                    continue
                target_mod = _module_by_id(modules, owner)
                if target_mod is None:
                    continue
                if target_mod["facade"] is None or target != target_mod["facade"]:
                    violations.append(
                        f"import-non-facade: {rel} imports {target} "
                        f"(module '{owner}' facade '{target_mod['facade']}')")
                elif owner not in importer_mod["depends_on"]:
                    violations.append(
                        f"import-forbidden-edge: {rel} imports facade of '{owner}' "
                        f"but '{importer}' does not declare depends_on '{owner}'")
    return sorted(set(violations))


def cmd_check(args):
    root_abs = _root_abs(args.root)
    data = _load_yaml(args.manifest)
    modules, _shared, violations = _validate_manifest(data, root_abs)
    violations.extend(_check_imports_and_dynamic(root_abs, modules))
    violations = sorted(set(violations))
    return {"ok": not violations, "violations": violations}


def _git_changed(worktree):
    try:
        diff = subprocess.run(
            ["git", "-C", worktree, "-c", "core.quotePath=false",
             "diff", "--name-only", "HEAD"],
            capture_output=True, text=True)
        untracked = subprocess.run(
            ["git", "-C", worktree, "-c", "core.quotePath=false",
             "ls-files", "--others", "--exclude-standard"],
            capture_output=True, text=True)
    except OSError as exc:
        raise CheckError(f"cannot run git: {exc}")
    if diff.returncode != 0:
        raise CheckError(f"git diff failed in {worktree}: {diff.stderr.strip()}")
    if untracked.returncode != 0:
        raise CheckError(f"git ls-files failed in {worktree}: {untracked.stderr.strip()}")
    paths = []
    for block in (diff.stdout, untracked.stdout):
        paths.extend(line for line in block.splitlines() if line.strip())
    return paths


def cmd_ownership(args):
    root_abs = _root_abs(args.root)
    data = _load_yaml(args.manifest)
    modules, _shared, violations = _validate_manifest(data, root_abs)
    module = _module_by_id(modules, args.module)
    if module is None:
        violations.append(f"unknown-module: {args.module}")
        return {"ok": False, "module": args.module, "violations": sorted(set(violations))}
    changed = list(args.changed or [])
    if args.worktree:
        changed.extend(_git_changed(args.worktree))
    if not changed:
        raise UsageError("ownership needs --worktree or at least one --changed path")
    owned = module["code_paths"] + module["test_paths"]
    for raw in changed:
        try:
            rel = _posix_rel(raw)
        except ValueError as exc:
            violations.append(f"ownership-outside: {raw!r} (invalid path: {exc})")
            continue
        if not any(_under(rel, p) for p in owned):
            violations.append(
                f"ownership-outside: {rel} (module '{module['id']}' owns {owned})")
    violations = sorted(set(violations))
    return {"ok": not violations, "module": module["id"], "violations": violations}


def cmd_contract(args):
    root_abs = _root_abs(args.root)
    if not os.path.isfile(args.task):
        raise CheckError(f"task file not found: {args.task}")
    text = _read_text(args.task)
    violations = []
    pins = []
    fields = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        match = CONTRACT_FIELD_RE.match(line)
        if not match:
            continue
        fields += 1
        value = match.group(1).strip().strip("`").strip()
        pin_match = PIN_RE.match(value)
        if not pin_match:
            violations.append(f"contract-pin-field-malformed: line {lineno}: {value}")
            continue
        raw_path, expected = pin_match.group(1), pin_match.group(2)
        try:
            rel = _posix_rel(raw_path)
        except ValueError as exc:
            violations.append(f"contract-pin-invalid-path: {value} ({exc})")
            continue
        target = os.path.join(root_abs, *rel.split("/"))
        if not os.path.isfile(target):
            violations.append(f"contract-pin-missing: {rel} not found under project root")
            pins.append({"path": rel, "expected": expected, "ok": False})
            continue
        with open(target, "rb") as fh:
            actual = hashlib.sha256(fh.read()).hexdigest()
        if actual != expected:
            violations.append(
                f"contract-pin-mismatch: {rel} expected={expected} actual={actual}")
            pins.append({"path": rel, "expected": expected, "actual": actual, "ok": False})
        else:
            pins.append({"path": rel, "expected": expected, "actual": actual, "ok": True})
    if fields == 0:
        violations.append("contract-pin-field-missing: no `contract: <path>@<sha256>` field in task")
    violations = sorted(set(violations))
    return {"ok": not violations, "violations": violations, "pins": pins}


def _parser():
    parser = argparse.ArgumentParser(prog="boundary_check", add_help=False)
    sub = parser.add_subparsers(dest="cmd")

    p_check = sub.add_parser("check")
    p_check.add_argument("--root", required=True)
    p_check.add_argument("--manifest", required=True)

    p_own = sub.add_parser("ownership")
    p_own.add_argument("--root", required=True)
    p_own.add_argument("--manifest", required=True)
    p_own.add_argument("--module", required=True)
    p_own.add_argument("--worktree")
    p_own.add_argument("--changed", action="append", default=[])

    p_contract = sub.add_parser("contract")
    p_contract.add_argument("--root", required=True)
    p_contract.add_argument("--task", required=True)
    return parser


def _parse(argv):
    try:
        with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
            return _parser().parse_args(argv)
    except SystemExit:
        return None


def _emit(payload, code):
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return code


def main(argv):
    args = _parse(argv)
    if args is None or args.cmd is None:
        return _emit({"ok": False, "violations": [],
                      "error": "usage error: check --root DIR --manifest PATH | "
                               "ownership --root DIR --manifest PATH --module ID "
                               "[--worktree DIR] [--changed PATH]... | "
                               "contract --root DIR --task FILE"}, 2)
    try:
        if args.cmd == "check":
            result = cmd_check(args)
        elif args.cmd == "ownership":
            result = cmd_ownership(args)
        elif args.cmd == "contract":
            result = cmd_contract(args)
        else:  # pragma: no cover
            raise UsageError(f"unknown subcommand: {args.cmd}")
    except UsageError as exc:
        return _emit({"ok": False, "violations": [], "error": str(exc)}, 2)
    except CheckError as exc:
        return _emit({"ok": False, "violations": [], "error": str(exc)}, 2)
    except OSError as exc:
        return _emit({"ok": False, "violations": [], "error": f"I/O error: {exc}"}, 2)
    return _emit(result, 0 if result.get("ok") else 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
