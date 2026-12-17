#!/usr/bin/env python3

"""
update_nav.py - rebuild the nav in zensical.toml from the docs/ folder.

What it does:
  * Builds the nav from files that are committed in git (git ls-files),
    not from whatever happens to be on disk. Google Drive conflict copies
    ("CX (1)"), stray drafts and macOS junk are left out automatically.
  * Replaces ONLY the existing `nav = [ ... ]` block, in place. Everything
    else in zensical.toml is kept exactly as it was. If there is no nav
    yet, it is inserted above the first [project.xxx] header, where TOML
    files it under [project].
  * Writes the nav as an indented tree, one page per line, so it reads
    like the mkdocs.yml nav.
  * Checks that the result still parses as TOML before saving (Python
    3.11+), and keeps a backup as zensical.toml.bak.

Usage (run from the repo root):
  python3 update_nav.py            # update zensical.toml
  python3 update_nav.py --dry-run  # print the new nav, change nothing

Rules:
  * index.md (or README.md) in a folder becomes that folder's landing page.
  * docs/index.md (or docs/README.md) becomes "Home", listed first.
  * Folders and pages are sorted alphabetically, case-insensitive.
  * Page titles come from file names: "ospf-ipv4.md" -> "OSPF IPv4".
    Add words to ACRONYMS to control how they are capitalized.
  * Uncommitted .md files are listed as a warning; `git add` them and
    run the script again to include them.
"""

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

CONFIG_FILE = Path("zensical.toml")
DEFAULT_DOCS_DIR = "docs"
IGNORED_DIRS = {"images", "img", "assets", "__pycache__"}
INDEX_NAMES = ("index.md", "readme.md")  # compared lowercased
INDENT = "  "

ACRONYMS = {
    "ip": "IP",
    "ipv4": "IPv4",
    "ipv6": "IPv6",
    "ssh": "SSH",
    "tcp": "TCP",
    "udp": "UDP",
    "poe": "PoE",
    "motd": "MoTD",
    "cpu": "CPU",
    "dhcp": "DHCP",
    "https": "HTTPS",
    "http": "HTTP",
    "ntp": "NTP",
    "oobm": "OOBM",
    "ospf": "OSPF",
    "icmp": "ICMP",
    "tftp": "TFTP",
    "tacacs": "TACACS",
    "usb": "USB",
    "ap": "AP",
    "arp": "ARP",
    "uid": "UID",
    "led": "LED",
    "asic": "ASIC",
    "asics": "ASICs",
    "ios": "IOS",
    "nx": "NX",
    "cx": "CX",
    "hpe": "HPE",
    "cli": "CLI",
    "vlan": "VLAN",
}


# ----------------------------------------------------------------- helpers

def git_lines(*args):
    out = subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout
    return [line for line in out.split("\0") if line]


def toml_str(s: str) -> str:
    """Quote a string for TOML (handles quotes and backslashes in names)."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def format_title(stem: str) -> str:
    """'ospf-ipv4' -> 'OSPF IPv4'; keeps existing capitals like 'WeakCiphers'."""
    words = stem.replace("_", " ").replace("-", " ").split()
    out = []
    for word in words:
        lower = word.lower()
        if lower in ACRONYMS:
            out.append(ACRONYMS[lower])
        else:
            out.append(word[0].upper() + word[1:])
    return " ".join(out)


def read_docs_dir(text: str) -> str:
    m = re.search(r'^\s*docs_dir\s*=\s*"([^"]+)"', text, re.M)
    return (m.group(1) if m else DEFAULT_DOCS_DIR).rstrip("/")


# ----------------------------------------------------------------- tree

def build_tree(paths):
    """Turn ['A/B/x.md', ...] into nested dicts: {'A': {'B': {'x.md': None}}}."""
    tree = {}
    for p in paths:
        node = tree
        parts = PurePosixPath(p).parts
        for folder in parts[:-1]:
            node = node.setdefault(folder, {})
        node[parts[-1]] = None
    return tree


def find_index(node):
    for name in node:
        if node[name] is None and name.lower() in INDEX_NAMES:
            # prefer index.md over README.md when both exist
            if name.lower() == "index.md":
                return name
    for name in node:
        if node[name] is None and name.lower() in INDEX_NAMES:
            return name
    return None


def render(node, rel, level):
    """Return TOML lines for the entries inside one folder."""
    pad = INDENT * level
    lines = []
    index = find_index(node)
    if index and rel:
        lines.append(f"{pad}{toml_str(rel + '/' + index)},")
    for name in sorted(node, key=str.lower):
        child = node[name]
        child_rel = f"{rel}/{name}" if rel else name
        if child is None:  # a page
            if name.lower() in INDEX_NAMES:
                continue
            title = format_title(PurePosixPath(name).stem)
            lines.append(f"{pad}{{ {toml_str(title)} = {toml_str(child_rel)} }},")
        else:  # a folder
            inner = render(child, child_rel, level + 1)
            if not inner:
                continue
            lines.append(f"{pad}{{ {toml_str(name)} = [")
            lines.extend(inner)
            lines.append(f"{pad}] }},")
    return lines


def build_nav(md_paths):
    tree = build_tree(md_paths)
    lines = []
    home = find_index(tree)
    if home:
        lines.append(f'{INDENT}{{ "Home" = {toml_str(home)} }},')
    for name in sorted(tree, key=str.lower):
        if tree[name] is None:
            if name.lower() in INDEX_NAMES:
                continue
            title = format_title(PurePosixPath(name).stem)
            lines.append(f"{INDENT}{{ {toml_str(title)} = {toml_str(name)} }},")
            continue
        inner = render(tree[name], name, 2)
        if inner:
            lines.append(f"{INDENT}{{ {toml_str(name)} = [")
            lines.extend(inner)
            lines.append(f"{INDENT}] }},")
    return "nav = [\n" + "\n".join(lines) + "\n]"


# ----------------------------------------------------------------- splice

def find_nav_block(text):
    """Return (start, end) of the top-level `nav = [ ... ]`, or None."""
    m = re.search(r"^nav\s*=\s*\[", text, re.M)
    if not m:
        return None
    depth, in_str, i = 0, False, m.end() - 1
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "#":  # comment to end of line
            nl = text.find("\n", i)
            i = len(text) if nl == -1 else nl
            continue
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return m.start(), i + 1
        i += 1
    raise ValueError("found 'nav = [' but no matching ']' - zensical.toml looks damaged")


def splice(text, nav):
    block = find_nav_block(text)
    if block:
        start, end = block
        before = text[:start]
        if re.search(r"^\[project\.[^\]]+\]", before, re.M):
            print("note: existing nav was below a [project.xxx] header "
                  "(Zensical ignored it); moving it under [project]")
            text = before.rstrip() + "\n" + text[end:]
            return splice(text, nav)
        return text[:start] + nav + text[end:]
    # No nav: insert above the first [project.xxx] header.
    m = re.search(r"^\[project\.[^\]]+\]", text, re.M)
    if m:
        return text[: m.start()] + nav + "\n\n" + text[m.start():]
    return text.rstrip() + "\n\n" + nav + "\n"


# ----------------------------------------------------------------- main

def main():
    dry_run = "--dry-run" in sys.argv[1:]

    if not CONFIG_FILE.is_file():
        sys.exit(f"Could not find {CONFIG_FILE}. Run this from the repo root.")
    text = CONFIG_FILE.read_text(encoding="utf-8")
    docs_dir = read_docs_dir(text)
    prefix = docs_dir + "/"

    try:
        tracked = git_lines("ls-files", "-z", "--", docs_dir)
        untracked = git_lines("ls-files", "-z", "--others", "--exclude-standard",
                              "--", docs_dir)
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("git ls-files failed - run this inside the git repo.")

    def keep(path):
        if not path.lower().endswith(".md"):
            return False
        parts = PurePosixPath(path[len(prefix):]).parts
        return not any(p.startswith(".") or p in IGNORED_DIRS for p in parts)

    md = sorted(p[len(prefix):] for p in tracked if keep(p))
    if not md:
        sys.exit(f"No committed .md files found under {docs_dir}/.")

    nav = build_nav(md)
    new_text = splice(text, nav)

    try:
        import tomllib
        try:
            data = tomllib.loads(new_text)
        except tomllib.TOMLDecodeError as exc:
            sys.exit(f"Refusing to write: result does not parse as TOML ({exc})")
        if "nav" not in data.get("project", {}):
            sys.exit("Refusing to write: nav did not end up under [project]")
    except ImportError:
        print("note: Python < 3.11, skipping TOML parse check")

    new_untracked = [p[len(prefix):] for p in untracked if keep(p)]

    if dry_run:
        print(nav)
    elif new_text == text:
        print("nav is already up to date - nothing changed.")
    else:
        CONFIG_FILE.with_suffix(".toml.bak").write_text(text, encoding="utf-8")
        CONFIG_FILE.write_text(new_text, encoding="utf-8")
        print(f"Updated nav in {CONFIG_FILE} ({len(md)} pages). "
              f"Backup: {CONFIG_FILE}.bak")

    if new_untracked:
        print("\nNot in nav because they aren't committed yet:")
        for p in new_untracked:
            print(f"  {prefix}{p}")
        print("git add them and run update_nav.py again to include them.")


if __name__ == "__main__":
    main()
