#!/usr/bin/env python3
"""Convert Claude skills -> GitHub Copilot skills.

  convert.py                # convert all skills in claudecode/skills -> ghcp/skills
  convert.py <name> [...]   # convert only the named skill(s)
  convert.py --test         # self-check

Keeps name/description (+context/compatibility), strips other frontmatter,
copies supporting files (scripts/, reference.md, ...). License-agnostic:
proprietary skills convert too; .gitignore keeps their output out of commits.
"""
import shutil, sys
from pathlib import Path
from common import (SRC_DIR, OUT_DIR, DESC_MAX, KEEP_KEYS, PROPRIETARY,
                    split_frontmatter, list_skills)


def convert_frontmatter(fields):
    out = {k: fields[k] for k in KEEP_KEYS if k in fields}
    stripped = set(fields) - set(out)
    if len(out.get("description", "")) > DESC_MAX:
        print(f"  warn: description >{DESC_MAX} chars ({out.get('name')})")
    fm = "".join(f"{k}: {v}\n" for k, v in out.items())
    return fm, stripped


def convert_skill(name):
    src, dst = SRC_DIR / name, OUT_DIR / name
    skill_md = src / "SKILL.md"
    if not skill_md.exists():
        print(f"  skip {name}: no SKILL.md"); return False
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    (dst / "LICENSE.txt").unlink(missing_ok=True)  # don't re-emit source license
    fields, body = split_frontmatter(skill_md.read_text())
    fm, stripped = convert_frontmatter(fields)
    (dst / "SKILL.md").write_text(f"---\n{fm}---\n{body}")
    tag = " [proprietary: gitignored]" if name in PROPRIETARY else ""
    print(f"converted {name}{tag}" + (f" (stripped {sorted(stripped)})" if stripped else ""))
    return True


def convert_all(names=None):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    names = names or list_skills(SRC_DIR)
    n = sum(convert_skill(x) for x in names)
    print(f"{n} skill(s) -> {OUT_DIR}")


def _test():
    import tempfile
    from common import split_frontmatter
    f, b = split_frontmatter("---\nname: x\ndescription: d\nlicense: MIT\n---\nbody")
    fm, stripped = convert_frontmatter(f)
    assert "name: x" in fm and "license" not in fm and stripped == {"license"}
    bf, bb = split_frontmatter("---\nname: y\ndescription: >\n  a\n  b\nlicense: MIT\n---\nbody")
    assert bf["description"] == "a b" and bb == "body"
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--test"]:
        _test()
    else:
        convert_all(args or None)
