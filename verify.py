#!/usr/bin/env python3
"""Verify converted GHCP skills, per skill.

  verify.py                 # gen missing scenarios + verify all skills
  verify.py <name> [...]    # verify named skill(s) (gen scenario if missing)
  verify.py --gen <name>    # (re)generate verify/<name>/scenario.md only
  verify.py --test          # self-check

Writes verify/<name>/scenario.md (test scenario, auto-derived from SKILL.md +
supporting docs) and verify/<name>/result.md (PASS/FAIL per check). Exits
non-zero if any skill fails.
"""
import datetime, re, sys
from pathlib import Path
from common import (SRC_DIR, OUT_DIR, VERIFY_DIR, DESC_MAX, KEEP_KEYS,
                    split_frontmatter, list_skills)


def _files(d):
    """Relative file set under d, excluding LICENSE.txt and generated SKILL.md diff noise."""
    d = Path(d)
    return {p.relative_to(d).as_posix() for p in d.rglob("*")
            if p.is_file() and p.name != "LICENSE.txt"}


def gen_scenario(name):
    """Derive a test scenario from the source SKILL.md (its repo guide) + sibling docs."""
    src = SRC_DIR / name / "SKILL.md"
    fields, body = split_frontmatter(src.read_text()) if src.exists() else ({}, "")
    desc = fields.get("description", "").strip()
    # trigger phrases: first sentences of description
    triggers = [s.strip() for s in re.split(r"(?<=[.!?])\s+", desc) if s.strip()][:3]
    headings = re.findall(r"^#{1,3}\s+(.+)$", body, re.M)[:8]
    docs = sorted(p.name for p in (SRC_DIR / name).glob("*.md") if p.name != "SKILL.md")
    scripts = sorted(p.name for p in (SRC_DIR / name).glob("scripts/*"))

    out = [f"# Test Scenario — {name}", "",
           f"Auto-derived from `claudecode/skills/{name}/SKILL.md`" +
           (f" and {', '.join(docs)}." if docs else "."), "",
           "## Trigger examples", ""]
    out += [f"- {t}" for t in triggers] or ["- (no description triggers found)"]
    out += ["", "## Expected behavior (from skill guide)", ""]
    out += [f"- covers: {h}" for h in headings] or ["- (no headings found)"]
    if scripts:
        out += ["", "## Bundled scripts to preserve", ""] + [f"- scripts/{s}" for s in scripts]
    out += ["", "## Checklist", "",
            "- [ ] SKILL.md present in ghcp output",
            "- [ ] name + description non-empty",
            f"- [ ] description <= {DESC_MAX} chars",
            "- [ ] only allowed frontmatter keys remain",
            "- [ ] supporting files copied from source",
            "- [ ] (manual) triggers above route to this skill", ""]
    dst = VERIFY_DIR / name / "scenario.md"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out))
    return dst


def verify_skill(name):
    """Run structural checks. Returns (ok, [(check, passed, detail)])."""
    out = OUT_DIR / name
    skill_md = out / "SKILL.md"
    checks = []

    def chk(label, cond, detail=""):
        checks.append((label, bool(cond), detail))

    exists = skill_md.exists()
    chk("SKILL.md present", exists)
    if exists:
        fields, _ = split_frontmatter(skill_md.read_text())
        chk("name non-empty", fields.get("name", "").strip(), fields.get("name", ""))
        chk("description non-empty", fields.get("description", "").strip())
        dlen = len(fields.get("description", ""))
        chk(f"description <= {DESC_MAX}", dlen <= DESC_MAX, f"{dlen} chars")
        extra = set(fields) - set(KEEP_KEYS)
        chk("only allowed frontmatter keys", not extra, f"extra={sorted(extra)}" if extra else "")
        src_files, out_files = _files(SRC_DIR / name), _files(out)
        missing = src_files - out_files
        chk("supporting files copied", not missing, f"missing={sorted(missing)}" if missing else "")
    ok = all(p for _, p, _ in checks)
    return ok, checks


def write_result(name, ok, checks):
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    lines = [f"# Verify Result — {name}", "",
             f"- run: {ts}", f"- status: {'PASS' if ok else 'FAIL'}", "",
             "| check | result | detail |", "|---|---|---|"]
    for label, passed, detail in checks:
        lines.append(f"| {label} | {'PASS' if passed else 'FAIL'} | {detail} |")
    dst = VERIFY_DIR / name / "result.md"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(lines) + "\n")


def run(names=None):
    names = names or list_skills(OUT_DIR)
    if not names:
        print("no skills in ghcp/skills — run convert.py first"); return 1
    failed = []
    for name in names:
        if not (VERIFY_DIR / name / "scenario.md").exists():
            gen_scenario(name)
        ok, checks = verify_skill(name)
        write_result(name, ok, checks)
        print(f"{'PASS' if ok else 'FAIL'} {name}"
              + ("" if ok else ": " + ", ".join(l for l, p, _ in checks if not p)))
        if not ok:
            failed.append(name)
    print(f"{len(names) - len(failed)}/{len(names)} passed")
    return 1 if failed else 0


def _test():
    import tempfile, common
    d = Path(tempfile.mkdtemp())
    (d / "s/SKILL.md").parent.mkdir(parents=True)
    (d / "s/SKILL.md").write_text("---\nname: s\ndescription: does X. and Y.\n---\n# Head\nbody")
    (d / "s/scripts").mkdir()
    (d / "s/scripts/run.sh").write_text("echo hi")
    common.SRC_DIR = common.OUT_DIR = d
    globals()["SRC_DIR"] = globals()["OUT_DIR"] = d
    ok, checks = verify_skill("s")
    assert ok, checks
    # break it: extra key + oversize desc
    (d / "s/SKILL.md").write_text("---\nname: s\ndescription: x\nlicense: MIT\n---\nb")
    ok2, checks2 = verify_skill("s")
    assert not ok2 and any(l.startswith("only allowed") and not p for l, p, _ in checks2)
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--test"]:
        _test()
    elif args[:1] == ["--gen"]:
        for n in args[1:] or list_skills(SRC_DIR):
            print("generated", gen_scenario(n))
    else:
        sys.exit(run(args or None))
