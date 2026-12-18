#!/usr/bin/env python3
"""Build the atlas pages from templates/ and data/.

Each template holds markers like /*@DATA:fife/proposals*/null. The build
replaces each marker with the contents of data/fife/proposals.json, so every
published page stays a single self-contained HTML file.

    python scripts/build.py           # write fife/index.html etc.
    python scripts/build.py --check   # exit 1 if a page is out of date
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARKER = re.compile(r"/\*@DATA:([a-z0-9_\-/]+)\*/null")


def render(template: str) -> str:
    def sub(m):
        path = ROOT / "data" / (m.group(1) + ".json")
        data = json.loads(path.read_text(encoding="utf-8"))
        # Compact JSON is valid JavaScript. Escape "</" so data can never close the script tag.
        return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return MARKER.sub(sub, template)


def main():
    check = "--check" in sys.argv
    stale = []
    for tpl in sorted((ROOT / "templates").glob("*.html")):
        out = ROOT / tpl.stem / "index.html"
        html = render(tpl.read_text(encoding="utf-8"))
        current = out.read_text(encoding="utf-8") if out.exists() else None
        if html != current:
            stale.append(str(out.relative_to(ROOT)))
            if not check:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(html, encoding="utf-8")
    if check and stale:
        print("Out of date: " + ", ".join(stale) + ". Run: python scripts/build.py")
        sys.exit(1)
    print(("Rebuilt: " + ", ".join(stale)) if stale else "All pages up to date.")


if __name__ == "__main__":
    main()
