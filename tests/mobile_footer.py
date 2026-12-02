"""Run after npm run build: python -m playwright install chromium && python tests/mobile_footer.py."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

dist = Path(__file__).resolve().parents[1] / "dist"
assert (dist / "index.html").is_file(), "Run npm run build first"

with ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=dist)
) as server, sync_playwright() as playwright:
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    browser = playwright.chromium.launch(
        executable_path=os.getenv("CHROMIUM_EXECUTABLE") or None
    )
    try:
        for width in (320, 390, 768, 900, 901, 1440):
            page = browser.new_page(viewport={"width": width, "height": 850})
            page.route(
                "**/*",
                lambda route: route.continue_()
                if route.request.url.startswith(url)
                else route.abort(),
            )
            page.goto(url, wait_until="load")
            footer_links = page.locator(".storefront-footer__menu a")
            assert footer_links.count() > 0
            assert footer_links.evaluate_all(
                "(links) => links.every(link => {"
                "const box = link.getBoundingClientRect(); "
                "return box.width > 0 && box.left >= 0 && box.right <= innerWidth;"
                "})"
            ), f"Footer links exceed {width}px"
            measured = page.evaluate("document.documentElement.scrollWidth")
            assert measured == width, f"Viewport {width}px has document width {measured}px"
            page.close()
    finally:
        browser.close()
        server.shutdown()
