#!/usr/bin/env python3
"""managed_jsonc.py — Council-managed entries in host opencode.jsonc.

Part of the dist channel (consensus sess-v4-dist-channel D2/D3.5): the aside
section registers its plugin with a RELATIVE path; uninstall removes exactly
that managed entry and nothing else.  Occupied foreign entries are never
overwritten (warn-not-overwrite).  Output protocol: single "MANAGEJC: <word>"
lines consumed by the sections; exit 0 normal, exit 3 on unparseable config
(caller warns — a corrupt host config must never fail the install).
"""
import json
import sys

USAGE = ("usage: managed_jsonc.py {add-plugin|remove-plugin} <path.jsonc> "
         "<package>")


def _strip_comments(text):
    """Drop // comments outside string literals, line-wise (string-aware)."""
    lines = []
    for line in text.splitlines():
        stripped = ''
        in_str = False
        escape_next = False
        i = 0
        while i < len(line):
            c = line[i]
            if escape_next:
                stripped += c
                escape_next = False
                i += 1
                continue
            if c == '\\' and in_str:
                stripped += c
                escape_next = True
                i += 1
                continue
            if c == '"':
                in_str = not in_str
                stripped += c
                i += 1
                continue
            if not in_str and c == '/' and i + 1 < len(line) and line[i + 1] == '/':
                break
            stripped += c
            i += 1
        lines.append(stripped)
    return '\n'.join(lines)


def _entry_package(entry):
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        pkg = entry.get("package")
        if isinstance(pkg, str):
            return pkg
    return None


def _load(path):
    try:
        with open(path, 'r') as fh:
            return json.loads(_strip_comments(fh.read()))
    except (OSError, ValueError) as exc:
        print("MANAGEJC: parse-error (%s)" % exc)
        sys.exit(3)


def _save(path, data):
    with open(path, 'w') as fh:
        fh.write(json.dumps(data, indent=2) + "\n")


def main(argv):
    if len(argv) != 4 or argv[1] not in ("add-plugin", "remove-plugin"):
        print(USAGE)
        return 2
    action, path, package = argv[1], argv[2], argv[3]
    data = _load(path)
    if not isinstance(data, dict):
        print("MANAGEJC: parse-error (top level is not an object)")
        return 3
    plugins = data.get("plugins")
    if plugins is None:
        plugins = []
    if not isinstance(plugins, list):
        # Foreign key shape we do not own — warn-not-overwrite, never rewrite.
        print("MANAGEJC: occupied")
        return 0

    if action == "add-plugin":
        for entry in plugins:
            if _entry_package(entry) == package:
                print("MANAGEJC: occupied")
                return 0
        plugins.append({
            "package": package,
            "options": {
                "keybind": "ctrl+alt+s",
                "aside": {"language": "ru"},
            },
        })
        data["plugins"] = plugins
        _save(path, data)
        print("MANAGEJC: added")
        return 0

    # remove-plugin — drop ONLY the matching managed entry, keep the rest.
    kept = [e for e in plugins if _entry_package(e) != package]
    if len(kept) == len(plugins):
        print("MANAGEJC: absent")
        return 0
    data["plugins"] = kept
    _save(path, data)
    print("MANAGEJC: removed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))