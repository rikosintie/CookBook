#!/usr/bin/env python3
import pathlib
import re

DOCS_DIR = pathlib.Path("docs")
CONFIG_FILE = pathlib.Path("zensical.toml")
IGNORED_DIRS = {"images", ".git", ".github", "__pycache__"}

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
}


def format_title(stem: str) -> str:
    words = stem.replace("_", " ").replace("-", " ").split()
    formatted = []
    for word in words:
        lower = word.lower()
        if lower in ACRONYMS:
            formatted.append(ACRONYMS[lower])
        else:
            formatted.append(word.capitalize())
    return " ".join(formatted)


def build_inline(base: pathlib.Path) -> list[str]:
    parts = []
    entries = sorted(base.iterdir(), key=lambda x: x.name.lower())

    overview_file = None
    for candidate in ("index.md", "README.md"):
        p = base / candidate
        if p.exists() and p.is_file():
            overview_file = p
            break

    if overview_file and base != DOCS_DIR:
        rel = overview_file.relative_to(DOCS_DIR).as_posix()
        parts.append(f'"{rel}"')

    for p in entries:
        if p.name.startswith(".") or p.name in IGNORED_DIRS:
            continue
        if p.is_dir():
            sub = build_inline(p)
            if sub:
                parts.append(f'{{ "{p.name}" = [{", ".join(sub)}] }}')
        elif p.suffix.lower() == ".md" and p.parent != DOCS_DIR:
            if p.name.lower() in ("index.md", "readme.md"):
                continue
            rel = p.relative_to(DOCS_DIR).as_posix()
            parts.append(f'{{ "{format_title(p.stem)}" = "{rel}" }}')

    return parts


def main() -> None:
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Could not find {CONFIG_FILE} in the current directory.")
    if not DOCS_DIR.exists():
        raise FileNotFoundError(f"Could not find {DOCS_DIR} in the current directory.")

    raw_toml = CONFIG_FILE.read_text(encoding="utf-8")
    cleaned_toml = re.sub(r"\n?nav\s*=\s*\[.*", "", raw_toml, flags=re.S).rstrip()

    home_target = "index.md" if (DOCS_DIR / "index.md").exists() else "README.md"
    nav_items = [f'  {{ "Home" = "{home_target}" }},'] + [
        f"  {item}," for item in build_inline(DOCS_DIR)
    ]

    updated_toml = cleaned_toml + "\n\nnav = [\n" + "\n".join(nav_items) + "\n]\n"
    CONFIG_FILE.write_text(updated_toml, encoding="utf-8")
    print("Updated nav in zensical.toml:")
    print("\n".join(nav_items))


if __name__ == "__main__":
    main()
