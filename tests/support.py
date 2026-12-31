"""Cross-platform helpers for the test suite.

The suite mostly targets a POSIX environment, but must remain runnable on
Windows: locate a real POSIX bash instead of the WSL stub in System32, write
fixture files with deterministic LF line endings, clean up read-only git
objects, and skip symlink-dependent tests when the OS denies symlink creation.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest


def _probe_bash(candidate):
    """Return True when *candidate* is a usable bash able to see OS paths.

    A bare ``bash`` on Windows resolves to ``System32\\bash.exe`` (the WSL
    launcher) before PATH is consulted.  When the WSL distro cannot access
    Windows paths the probe fails, so such a candidate is rejected rather
    than breaking every shell-script test.
    """
    if not candidate:
        return False
    if os.path.sep in candidate or (os.altsep and os.altsep in candidate):
        if not os.path.isfile(candidate):
            return False
    try:
        with tempfile.TemporaryDirectory(prefix="council-bash-probe-") as d:
            probe = os.path.join(d, "probe.txt")
            with open(probe, "w", encoding="ascii", newline="\n") as fh:
                fh.write("ok\n")
            res = subprocess.run(
                [candidate, "-c", "cat probe.txt"],
                cwd=d, capture_output=True, text=True, timeout=20,
            )
            return res.returncode == 0 and res.stdout.strip() == "ok"
    except Exception:
        return False


def _bash_candidates():
    env = os.environ.get("COUNCIL_TEST_BASH")
    if env:
        yield env
    seen = set()
    def add(cand):
        if cand and cand not in seen:
            seen.add(cand)
            return cand
        return None
    which = shutil.which("bash")
    c = add(which)
    if c:
        yield c
    if os.name == "nt":
        git = shutil.which("git")
        if git:
            git_root = os.path.dirname(os.path.dirname(os.path.abspath(git)))
            for rel in (os.path.join("bin", "bash.exe"),
                        os.path.join("usr", "bin", "bash.exe")):
                cand = os.path.join(git_root, rel)
                c = add(cand)
                if c and os.path.isfile(c):
                    yield c
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        known = [
            os.path.join(pf, "Git", "bin", "bash.exe"),
            os.path.join(pf, "Git", "usr", "bin", "bash.exe"),
            os.path.join(pf86, "Git", "bin", "bash.exe"),
            os.path.join(pf86, "Git", "usr", "bin", "bash.exe"),
            os.path.join(local, "Programs", "Git", "bin", "bash.exe"),
            r"C:\Scoop\apps\git\current\bin\bash.exe",
            r"C:\Scoop\apps\git\current\usr\bin\bash.exe",
            r"C:\Scoop\shims\bash.exe",
            r"C:\msys64\usr\bin\bash.exe",
            r"C:\msys64\ucrt64\bin\bash.exe",
            r"C:\cygwin64\bin\bash.exe",
            r"C:\cygwin\bin\bash.exe",
        ]
        for cand in known:
            if not os.path.isfile(cand):
                continue
            c = add(cand)
            if c:
                yield c
        for d in os.environ.get("PATH", "").split(os.pathsep):
            if not d:
                continue
            cand = os.path.join(d, "bash.exe")
            if not os.path.isfile(cand):
                continue
            c = add(cand)
            if c:
                yield c


def find_bash():
    """Locate a usable POSIX bash, or return None."""
    for cand in _bash_candidates():
        if _probe_bash(cand):
            return cand
    return None


BASH = find_bash()


def require_bash():
    """Skip the calling module/test when no usable POSIX bash exists."""
    if BASH is None:
        raise unittest.SkipTest(
            "no usable POSIX bash found (set COUNCIL_TEST_BASH to override)")
    return BASH


def require_posix_venv():
    """Skip tests that install the docassist section on non-POSIX hosts.

    ``20-docassist.sh`` hardcodes the POSIX venv layout
    (``.council/venv/bin/python``), while Windows ``python -m venv`` creates
    ``Scripts/python.exe``.  Adapting the product script is out of scope for
    the test-suite cross-platform work.
    """
    if os.name == "nt":
        raise unittest.SkipTest(
            "docassist dist section expects POSIX venv layout (bin/python); "
            "not available on Windows")


def bash_path(path):
    """Return *path* spelled the way the resolved bash sees it.

    POSIX tools invoked by shell scripts (notably tar) reject Windows drive
    paths such as ``C:\\...``; ask bash itself for the equivalent path under
    its own root (e.g. ``/c/...`` for Git Bash, ``/mnt/c/...`` for WSL).
    """
    path = os.fspath(path)
    if BASH is None or os.name != "nt":
        return path
    abs_path = os.path.abspath(path)
    parent, name = os.path.split(abs_path)
    try:
        res = subprocess.run(
            [BASH, "-c", 'cd "$1" && pwd', "_", parent],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return path
    posix_parent = res.stdout.strip()
    if res.returncode == 0 and posix_parent:
        return posix_parent.rstrip("/") + "/" + name
    return path


def write_lf(path, text):
    """Write UTF-8 text with LF line endings on every platform."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def rmtree_force(path):
    """Remove a temp tree even when it contains read-only files.

    Git objects are read-only on Windows; shutil.rmtree fails there unless the
    bits are cleared first.  Errors are ignored (best-effort cleanup).
    """
    if not path or not os.path.lexists(path):
        return
    if os.name == "nt":
        for root, dirs, files in os.walk(path):
            for name in files + dirs:
                p = os.path.join(root, name)
                try:
                    os.chmod(p, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
                except OSError:
                    pass
    shutil.rmtree(path, ignore_errors=True)


def symlink_or_skip(testcase, src, dst):
    """Create a symlink, or skip the test when the OS denies it."""
    try:
        os.symlink(src, dst)
    except (OSError, NotImplementedError) as exc:
        testcase.skipTest("symlink is not available in this environment: %s" % exc)
