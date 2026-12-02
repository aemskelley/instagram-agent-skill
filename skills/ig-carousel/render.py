#!/usr/bin/env python3
"""
render.py - turn a carousel HTML file into upload-ready PNG slides.

Instagram wants one image per slide, 1080x1350 (4:5), JPEG or PNG. A PDF is
not uploadable, so this screenshots each <section> of the HTML file to its own
PNG at exactly that size.

The HTML contract: one <section> per slide, each styled
width:1080px; height:1350px. Anything else on the page is ignored.

Usage
  python3 render.py slides.html                  # -> slides/slide-01.png ...
  python3 render.py slides.html --out ./export
  python3 render.py slides.html --selector .slide

Needs Playwright for Python and a Chromium it can launch:
  pip install playwright && python3 -m playwright install chromium
If Chromium is already installed somewhere else, point at it with
  --chromium /path/to/chrome
"""

import argparse
import os
import pathlib
import sys

WIDTH, HEIGHT = 1080, 1350


def main():
    ap = argparse.ArgumentParser(description="Render carousel slides to 1080x1350 PNGs.")
    ap.add_argument("html", help="HTML file with one <section> per slide")
    ap.add_argument("--out", help="output folder (default: next to the HTML, named after it)")
    ap.add_argument("--selector", default="section", help="CSS selector for one slide")
    ap.add_argument("--chromium", help="path to a Chromium/Chrome binary to use")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed. Run:\n"
              "  pip install playwright && python3 -m playwright install chromium",
              file=sys.stderr)
        sys.exit(2)

    src = pathlib.Path(args.html).resolve()
    if not src.is_file():
        print(f"no such file: {src}", file=sys.stderr)
        sys.exit(2)
    out = pathlib.Path(args.out) if args.out else src.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        launch = {"executable_path": args.chromium} if args.chromium else {}
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT},
                                device_scale_factor=1)
        page.goto(src.as_uri())
        page.wait_for_load_state("networkidle")
        slides = page.query_selector_all(args.selector)
        if not slides:
            print(f"no elements match '{args.selector}' in {src.name}", file=sys.stderr)
            sys.exit(1)
        if len(slides) > 20:
            print(f"warning: {len(slides)} slides; Instagram takes 20 at most", file=sys.stderr)
        for i, el in enumerate(slides, 1):
            box = el.bounding_box() or {}
            w, h = round(box.get("width", 0)), round(box.get("height", 0))
            path = out / f"slide-{i:02d}.png"
            el.screenshot(path=str(path))
            note = "" if (w, h) == (WIDTH, HEIGHT) else f"   ! {w}x{h}, want {WIDTH}x{HEIGHT}"
            print(f"{path}{note}")
        browser.close()
    print(f"\n{len(slides)} slide(s) in {os.path.relpath(out)}")


if __name__ == "__main__":
    main()
