"""audit-invariants advisory of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Composite advisory audit-invariants predicate (all medium
severity): four sub-predicates — sole compliance checker (DOC-A-01),
pre-commit hook wiring (DOC-A-17 / DOC-C-04), classify_bump read-only
discipline (DOC-C-03), Documentation Worker skill no-git (DOC-M-02).
Exact predicates and messages copied verbatim from the pre-split
monolith.  DOC-M-02 allows subprocess.run on git here; tools/ itself is
exempt from the skill's no-git restriction (consensus
sess-docs-rules-exemptions).
"""
import ast
import os

from .finding import _finding


def _classify_bump_write_mode(mode_val: str) -> bool:
    """True when mode_val represents a write-mode ('w','a','x','w+','r+',...)."""
    return "+" in mode_val or mode_val in {"w", "a", "x"}


def _open_call_args(node: ast.Call):
    """(mode_val, path_val) string literals of an ``open()`` call node
    (positional args and file/path/mode keywords); None when either is
    not a string constant (split helper, exact original extraction)."""
    mode_val: str | None = None
    path_val: str | None = None
    if node.args:
        path_node = node.args[0]
        if isinstance(path_node, ast.Constant) and isinstance(path_node.value, str):
            path_val = path_node.value
        if len(node.args) > 1:
            m_node = node.args[1]
            if isinstance(m_node, ast.Constant) and isinstance(m_node.value, str):
                mode_val = m_node.value
    for kw in node.keywords:
        if kw.arg == "mode":
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                mode_val = kw.value.value
        elif kw.arg in ("file", "path"):
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                path_val = kw.value.value
    return mode_val, path_val


def _open_call_finding(cb_abs: str, root: str, node: ast.Call):
    """DOC-C-03 finding for one write-mode ``open()`` targeting a controlled
    path, or None (split helper for _check_classify_bump_readonly)."""
    mode_val, path_val = _open_call_args(node)
    if mode_val is None or path_val is None:
        return None
    if not _classify_bump_write_mode(mode_val):
        return None
    if not any(p in path_val for p in ("docs/", "CHANGELOGS/", "docs-manifest.yaml")):
        return None
    return _finding(
        "audit-invariants", "medium",
        os.path.relpath(cb_abs, root).replace("\\", "/"),
        f"classify_bump.py writes to controlled path '{path_val}' "
        f"(mode '{mode_val}'); it must be read-only, logging "
        f"only to tools/state/ (DOC-C-03)")


def _check_classify_bump_readonly(cb_abs: str, root: str) -> list:
    """DOC-C-03: walk AST of classify_bump.py; any write-mode open() whose
    string-literal path targets docs/ or CHANGELOGS/ or docs-manifest.yaml is flagged."""
    findings = []
    try:
        with open(cb_abs, encoding="utf-8") as fh:
            src = fh.read()
    except (OSError, UnicodeDecodeError):
        return findings
    try:
        tree = ast.parse(src, filename=cb_abs)
    except SyntaxError:
        return findings
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_open_func = (isinstance(func, ast.Name) and func.id == "open") or \
                        (isinstance(func, ast.Attribute) and func.attr == "open")
        if not is_open_func:
            continue
        finding = _open_call_finding(cb_abs, root, node)
        if finding is not None:
            findings.append(finding)
    return findings


def _has_git_literal_in_call(call_node: ast.Call) -> bool:
    """True when any string literal argument inside *call_node* equals 'git'
    or contains 'git' as a separate word token.  Tokens are compared by
    splitting on whitespace so that 'legit', 'big', etc. do NOT match."""
    for arg in call_node.args:
        for child in ast.walk(arg):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                s = child.value
                if s == "git" or "git" in s.split():
                    return True
    for kw in call_node.keywords:
        for child in ast.walk(kw.value):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                s = child.value
                if s == "git" or "git" in s.split():
                    return True
    return False


def _is_subprocess_call(func) -> bool:
    """True for subprocess.run/Popen/call/check_output/check_call and
    os.system call shapes (split helper for _has_git_call, exact original)."""
    if isinstance(func, ast.Attribute):
        inner = func.value
        if isinstance(inner, ast.Name):
            if inner.id == "subprocess" and func.attr in (
                "run", "Popen", "call", "check_output", "check_call"):
                return True
            if inner.id == "os" and func.attr == "system":
                return True
        elif isinstance(inner, ast.Attribute):
            # chained attribute like subprocess.subprocess.run
            if (isinstance(inner.value, ast.Name)
                    and inner.value.id == "subprocess"
                    and func.attr in ("run", "Popen", "call",
                                      "check_output", "check_call")):
                return True
    return False


def _has_git_call(tree) -> bool:
    """True when the tree contains a subprocess/os-system call carrying a
    'git' string literal (split helper for _check_skill_no_git)."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _is_subprocess_call(node.func) and _has_git_literal_in_call(node):
            return True
    return False


def _check_skill_no_git(skills_dir: str, root: str) -> list:
    """DOC-M-02: recurse .agents/skills/documentation/**/*.py; flag files
    that invoke subprocess/git-executable with a 'git' string literal."""
    findings = []
    for dirpath, dirnames, filenames in os.walk(skills_dir):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            abs_path = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_path, root).replace("\\", "/")
            try:
                src = open(abs_path, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            try:
                tree = ast.parse(src, filename=abs_path)
            except SyntaxError:
                continue
            if _has_git_call(tree):
                findings.append(_finding(
                    "audit-invariants", "medium", rel,
                    f"Documentation Worker skill file '{rel}' invokes git via "
                    f"subprocess; the skill never runs git (DOC-M-02)"))
    return findings


def _sole_audit_engine_findings(root: str, tools_dir: str) -> list:
    """a) DOC-A-01 sole audit engine: only tools/check_all.py may contain
    'audit engine' in its module docstring (split helper, exact wording)."""
    findings = []
    if not os.path.isdir(tools_dir):
        return findings
    for name in os.listdir(tools_dir):
        if not name.endswith(".py"):
            continue
        if name == "check_all.py":
            continue
        abs_path = os.path.join(tools_dir, name)
        rel = os.path.relpath(abs_path, root).replace("\\", "/")
        try:
            with open(abs_path, encoding="utf-8") as fh:
                src_text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        try:
            tree = ast.parse(src_text, filename=abs_path)
        except SyntaxError:
            continue
        docstring = ast.get_docstring(tree)
        if docstring is not None and "audit engine" in docstring.lower():
            findings.append(_finding(
                "audit-invariants", "medium", rel,
                f"file '{rel}' self-describes as an 'audit engine'; "
                f"tools/check_all.py is the only audit engine (DOC-A-01)"))
    return findings


def _hook_findings(tools_dir: str) -> list:
    """b) DOC-A-17 + DOC-C-04 pre-commit hook: tools/hooks/pre-commit must
    exist, reference check_all.py, and always exit 0.  Activates when the
    tools/ tree exists; silent skip otherwise (split helper)."""
    if not os.path.isdir(tools_dir):
        return []
    hooks_dir = os.path.join(tools_dir, "hooks")
    hook_path = os.path.join(hooks_dir, "pre-commit") if os.path.isdir(
        hooks_dir) else None
    if hook_path is None or not os.path.isfile(hook_path):
        return [_finding(
            "audit-invariants", "medium", "tools/hooks/pre-commit",
            "advisory pre-commit hook tools/hooks/pre-commit is missing; "
            "the audit engine must be invoked pre-commit and post-commit "
            "(DOC-A-17)")]
    try:
        with open(hook_path, encoding="utf-8") as fh:
            hook_text = fh.read()
    except (OSError, UnicodeDecodeError):
        return []  # unreadable → skip both checks
    return _hook_content_findings(hook_text)


def _hook_content_findings(hook_text: str) -> list:
    """b) content predicates on a readable hook: reference check_all.py
    (DOC-A-17) and contain 'exit 0' (DOC-C-04)."""
    findings = []
    if "check_all.py" not in hook_text:
        findings.append(_finding(
            "audit-invariants", "medium", "tools/hooks/pre-commit",
            "hook does not reference check_all.py; "
            "must invoke the audit engine (DOC-A-17)"))
    if "exit 0" not in hook_text:
        findings.append(_finding(
            "audit-invariants", "medium", "tools/hooks/pre-commit",
            "hook does not contain 'exit 0'; must always exit 0 "
            "in warn mode (DOC-C-04)"))
    return findings


def check_audit_invariants(root: str) -> list:
    """Composite advisory audit-invariants predicate (all medium severity).

    Four sub-predicates, each silent-skip when the relevant artifact is absent:

    a) DOC-A-01  sole audit engine  – only tools/check_all.py may contain
       "audit engine" in its module docstring.
    b) DOC-A-17 + DOC-C-04  pre-commit hook – tools/hooks/pre-commit must exist,
       reference check_all.py, and always exit 0.
    c) DOC-C-03  classify_bump read-only – classify_bump.py must not write to
       controlled paths (docs/, CHANGELOGS/, docs-manifest.yaml).
    d) DOC-M-02  skill never runs git – Documentation Worker skill Python files
       must not invoke subprocess with "git".

    Returns at most medium-severity findings; never gates."""
    findings: list[dict] = []
    tools_dir = os.path.join(root, "tools")
    # --- a) sole audit engine (DOC-A-01) -----------------------------------
    findings.extend(_sole_audit_engine_findings(root, tools_dir))
    # --- b) pre-commit hook (DOC-A-17, DOC-C-04) ----------------------------
    findings.extend(_hook_findings(tools_dir))
    # --- c) classify_bump read-only (DOC-C-03) -------------------------------
    cb_path = os.path.join(root, "tools", "classify_bump.py")
    if os.path.isfile(cb_path):
        findings.extend(_check_classify_bump_readonly(cb_path, root))
    # --- d) skill never runs git (DOC-M-02) ----------------------------------
    skills_dir = os.path.join(root, ".agents", "skills", "documentation")
    if os.path.isdir(skills_dir):
        findings.extend(_check_skill_no_git(skills_dir, root))
    return findings