#!/usr/bin/env python3
"""Shared helpers for convert.py / verify.py."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "claudecode" / "skills"
OUT_DIR = ROOT / "ghcp" / "skills"
VERIFY_DIR = ROOT / "verify"

DESC_MAX = 1024  # ponytail: GHCP description ceiling; bump if spec changes
KEEP_KEYS = ("name", "description", "context", "compatibility")

# ponytail: Anthropic proprietary skills — convert locally but never commit derivatives
PROPRIETARY = {"docx", "pdf", "pptx", "xlsx"}


def split_frontmatter(text):
    """Parse leading YAML frontmatter into (dict, body). Handles | and > block scalars."""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.DOTALL)
    if not m:
        return {}, text
    fields, lines, i = {}, m.group(1).splitlines(), 0
    while i < len(lines):
        line = lines[i]; i += 1
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        k, v = (s.strip() for s in line.split(":", 1))
        if v in ("|", ">"):  # block scalar: gather indented lines
            block = []
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip()); i += 1
            v = "\n".join(block) if v == "|" else " ".join(block).strip()
        fields[k] = v.strip("\"'")
    return fields, m.group(2)


def list_skills(base):
    """Skill names = dirs under base containing SKILL.md."""
    base = Path(base)
    if not base.exists():
        return []
    return sorted(p.parent.name for p in base.glob("*/SKILL.md"))
