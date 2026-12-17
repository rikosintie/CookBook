#!/usr/bin/env python3
"""
check_nav.py - verify every nav path in zensical.toml against git.

Why: macOS (and Windows) treat file names as case-insensitive, so a nav
entry like "ospf-IPv4.md" works on the Mac but breaks the GitHub Actions
build, which runs on case-sensitive Linux. This script compares nav paths
against `git ls-files`, which always reports the exact name git stores.

Checks:
  ERROR  MISSING   nav path is not in git and not on disk
  ERROR  CASE      nav path differs from the git file only by capitalization
  ERROR  UNTRACKED file exists but was never committed (site build won't have it)
  ERROR  NAV       nav is not under [project] (e.g. placed after [project.theme])
  WARN   ORPHAN    .md file committed under docs/ but not listed in nav

Usage (from anywhere inside the repo):
  python3 check_nav.py            # checks ./zensical.toml at the repo root
  python3 check_nav.py path/to/zensical.toml

Exit code 0 = no errors, 1 = errors found (usable as a git pre-push hook).
Needs only the Python standard library. Works on Python 3.8+; uses tomllib
on 3.11+ for a full parse, and falls back to a text scan on older Pythons
(like the macOS system python3).
"""

import re
import subprocess
import sys
from pathlib import Path


def git(*args, cwd):
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    )
    return result.stdout


def flatten_nav(node, out):
    """Collect every page path from a nav structure (lists / dicts / strings)."""
    if isinstance(node, str):
        if not node.startswith(("http://", "https://")):
            out.append(node)
    elif isinstance(node, list):
        for item in node:
            flatten_nav(item, out)
    elif isinstance(node, dict):
        for value in node.values():
            flatten_nav(value, out)


def load_config(toml_path):
    """Return (nav_paths, docs_dir, errors)."""
    errors = []
    text = toml_path.read_text(encoding="utf-8")

    try:
        import tomllib  # Python 3.11+
    except ImportError:
        tomllib = None

    if tomllib is not None:
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            print(f"ERROR  TOML      {toml_path.name} does not parse: {exc}")
            sys.exit(1)
        project = data.get("project", {})
        docs_dir = project.get("docs_dir", "docs")
        nav = project.get("nav")
        if nav is None:
            if "nav" in project.get("theme", {}):
                errors.append(
                    "ERROR  NAV       nav is under [project.theme], so Zensical "
                    "ignores it. Move it above the first [project.xxx] header."
                )
                nav = project["theme"]["nav"]
            else:
                errors.append("ERROR  NAV       no nav found under [project]")
                nav = []
        paths = []
        flatten_nav(nav, paths)
        return paths, docs_dir, errors

    # Fallback for Python < 3.11: scan the text of the nav block.
    print("note: Python < 3.11, using text scan (no TOML syntax check)\n")
    m = re.search(r'^\s*docs_dir\s*=\s*"([^"]+)"', text, re.M)
    docs_dir = m.group(1) if m else "docs"
    m = re.search(r"^nav\s*=\s*\[", text, re.M)
    if not m:
        errors.append("ERROR  NAV       no top-level 'nav = [' found")
        return [], docs_dir, errors
    # Warn if nav appears after a [project.xxx] table header.
    before = text[: m.start()]
    if re.search(r"^\[project\.[^\]]+\]", before, re.M):
        errors.append(
            "ERROR  NAV       nav appears after a [project.xxx] header, so "
            "Zensical ignores it. Move it above the first [project.xxx] header."
        )
    # Take text from 'nav = [' to the matching closing bracket.
    depth, i, in_str = 0, m.end() - 1, False
    while i < len(text):
        ch = text[i]
        if ch == '"' and text[i - 1] != "\\":
            in_str = not in_str
        elif not in_str:
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    break
        i += 1
    block = text[m.end() - 1 : i + 1]
    # Page paths are the values after '=' that end in .md
    paths = re.findall(r'=\s*"([^"]+\.md)"', block)
    paths += re.findall(r'\[\s*"([^"]+\.md)"', block)  # section index pages
    paths += re.findall(r',\s*"([^"]+\.md)"', block)
    # De-duplicate while keeping order
    seen, unique = set(), []
    for p in paths:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique, docs_dir, errors


def main():
    try:
        root = Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd()).strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR  not inside a git repository")
        return 1

    toml_path = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "zensical.toml"
    if not toml_path.is_file():
        print(f"ERROR  {toml_path} not found")
        return 1

    nav_paths, docs_dir, errors = load_config(toml_path)
    docs_prefix = docs_dir.rstrip("/") + "/"

    tracked = set(git("ls-files", "-z", cwd=root).split("\0")) - {""}
    untracked = set(
        git("ls-files", "-z", "--others", "--exclude-standard", cwd=root).split("\0")
    ) - {""}
    tracked_lower = {}
    for f in tracked:
        tracked_lower.setdefault(f.lower(), []).append(f)

    ok = 0
    for page in nav_paths:
        full = docs_prefix + page
        if full in tracked:
            ok += 1
        elif full.lower() in tracked_lower:
            actual = tracked_lower[full.lower()][0][len(docs_prefix):]
            errors.append(f"ERROR  CASE      {page}\n                 git has: {actual}")
        elif full in untracked:
            errors.append(f"ERROR  UNTRACKED {page}  (run: git add \"{full}\")")
        else:
            errors.append(f"ERROR  MISSING   {page}")

    # Compare lowercased so a CASE error isn't also reported as an orphan.
    nav_set = {(docs_prefix + p).lower() for p in nav_paths}
    orphans = sorted(
        f for f in tracked
        if f.startswith(docs_prefix) and f.endswith(".md")
        and f.lower() not in nav_set
    )

    for line in errors:
        print(line)
    for f in orphans:
        print(f"WARN   ORPHAN    {f[len(docs_prefix):]}  (committed, not in nav)")

    print(
        f"\n{len(nav_paths)} nav pages: {ok} OK, "
        f"{len(errors)} error(s), {len(orphans)} warning(s)"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
