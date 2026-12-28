"""Export one SVG from a trusted local HTML file."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="HTML file with one SVG")
    parser.add_argument("output", type=Path, help="destination PNG")
    parser.add_argument("--selector", default="svg", help="unique figure selector")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("output must be a PNG")
    if args.output.exists():
        parser.error("Choose a new output path")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(
            java_script_enabled=False,
            offline=True,
            viewport={"width": 1440, "height": 1080},
            device_scale_factor=4,
        )
        page.route("https://**", lambda route: route.abort())
        page.route("http://**", lambda route: route.abort())
        page.goto(args.source.resolve(strict=True).as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        figure = page.locator(args.selector)
        if figure.count() != 1:
            parser.error("Expected one figure. Pass a unique --selector.")
        png = figure.screenshot(animations="disabled")
        browser.close()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as output:
        output.write(png)
    print(
        f"{args.output} ({int.from_bytes(png[16:20], 'big')} × {int.from_bytes(png[20:24], 'big')})"
    )


if __name__ == "__main__":
    main()
