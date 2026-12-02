#!/usr/bin/env python3
"""
package.py - build one zip per skill for upload to claude.ai.

claude.ai takes custom skills as zip files (Settings > Capabilities > Skills),
one skill per zip, with code execution turned on so the Python tools run.
Each zip holds a single folder named after the skill.

Skills that use files from another skill get copies bundled in:
  ig-viral  <- ig-reel/hooks.json, ig-reel/hookscore.py

Usage
  python3 scripts/package.py              # -> dist/ig-reel.zip, dist/ig-style.zip ...
  python3 scripts/package.py ig-reel      # just one
"""

import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
DIST = ROOT / "dist"
BUNDLE = {"ig-viral": [SKILLS / "ig-reel" / "hooks.json", SKILLS / "ig-reel" / "hookscore.py"]}
SKIP = {"__pycache__", ".DS_Store"}


def build(skill_dir):
    name = skill_dir.name
    out = DIST / f"{name}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(skill_dir.rglob("*")):
            if f.is_file() and not SKIP.intersection(f.parts) and f.suffix != ".pyc":
                z.write(f, f"{name}/{f.relative_to(skill_dir)}")
        for extra in BUNDLE.get(name, []):
            z.write(extra, f"{name}/{extra.name}")
    return out


def main():
    wanted = set(sys.argv[1:])
    DIST.mkdir(exist_ok=True)
    dirs = [d for d in sorted(SKILLS.iterdir()) if (d / "SKILL.md").is_file()]
    if wanted:
        dirs = [d for d in dirs if d.name in wanted]
    for d in dirs:
        print(build(d).relative_to(ROOT))


if __name__ == "__main__":
    main()
