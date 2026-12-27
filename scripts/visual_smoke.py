"""Browser-level checks for the actual static website and its local data.

Run after installing Playwright and Chromium:
    python -m pip install playwright
    python -m playwright install chromium
    python scripts/visual_smoke.py --site website --out .runs/previews

The temporary HTTP server binds only to loopback. Chromium fetches the
unmodified HTML, CSS, JS and both JSON receipts as a normal browser would.
No external network service, model endpoint or paid inference is contacted.
"""

from __future__ import annotations

import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def exercise_local(page):
    """Check ID joins, coverage, export, stale-result rejection and no uploads."""

    page.evaluate("""async () => { await document.fonts.load('700 16px "IBM Plex Sans"'); }""")
    requests = []
    page.on("request", lambda r: requests.append(r.url))

    def load(field, rows):
        data = b"".join((json.dumps(row) + "\n").encode() for row in rows)
        page.locator("#" + field).set_input_files(
            {"name": "test.jsonl", "mimeType": "application/x-ndjson", "buffer": data})

    load("key", [["a", "One"], ["b", "two"], ["c", "三"]])
    load("responses", [["b", "Two"], ["a", "One"]])
    page.click("#score")
    page.wait_for_selector("#report")
    assert "1 / 2" in page.inner_text("#summary")
    assert "1 missing" in page.inner_text("#coverage")
    with page.expect_download() as download:
        page.click("#export")
    report = json.loads(download.value.path().read_bytes())
    assert report["full_accuracy"] is None and report["graded_accuracy"] == 0.5
    for invalid in ([["a", "One"], ["a", "One"]], [["unknown", "bad"]], [["bad"]]):
        load("responses", invalid)
        assert page.locator("#report").is_hidden()
        page.click("#score")
        page.get_by_text("Replay stopped.", exact=False).wait_for(timeout=4000)
        assert page.locator("#report").is_hidden()
    assert not [url for url in requests if url.startswith("http")], requests
    load("responses", [])
    page.click("#score")
    page.wait_for_selector("#report")
    assert "No graded" in page.inner_text("#summary")
    assert "Full accuracy unavailable" in page.inner_text("#coverage")
    page.click("#reset")


class _QuietFileHandler(SimpleHTTPRequestHandler):
    """Serve local test assets without polluting CI logs with access lines."""

    def log_message(self, *_: object) -> None:
        return


def run(site: Path, out: Path, browser_path: str | None = None) -> None:
    """Exercise desktop/mobile website behavior over a real loopback origin."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install playwright to run browser QA") from exc

    site = site.resolve(strict=True)
    required = (
        "index.html", "app.js", "style.css", "graphwalks.html",
        "graphwalks.js", "graphwalks.css", "graphwalks-audit.json",
        "graphwalks-control.json", "graphwalks-gemini-feasibility.json",
        "graphwalks-input-feasibility.svg", "check.html", "base.css",
        "fonts/IBMPlexSans-Regular.woff2", "fonts/IBMPlexSans-Medium.woff2", "fonts/IBMPlexSans-SemiBold.woff2", "fonts/IBMPlexSans-Bold.woff2", "fonts/IBMPlexMono-Regular.woff2", "fonts/IBMPlexMono-Bold.woff2",
    )
    for filename in required:
        if not (site / filename).is_file():
            raise FileNotFoundError(f"Missing website asset: {filename}")
    out.mkdir(parents=True, exist_ok=True)

    handler = partial(_QuietFileHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as api:
            options: dict[str, object] = {
                "headless": True, "args": ["--no-sandbox"],
            }
            if browser_path:
                options["executable_path"] = browser_path
            browser = api.chromium.launch(**options)
            try:
                for label, width, height in (
                    ("desktop", 1440, 900),
                    ("mobile", 390, 844),
                ):
                    for name in ("index", "graphwalks", "replay", "causal", "local", "pilot"):
                        page = browser.new_page(
                            viewport={"width": width, "height": height},
                            reduced_motion="reduce",
                        )
                        errors: list[str] = []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        try:
                            response = page.goto(
                                f"{origin}/{name}.html", wait_until="load",
                                timeout=30_000,
                            )
                            assert response is not None and response.status == 200
                            # Verify the shared neutral, sans-serif interface and
                            # reject regressions to decorative italic headings.
                            # Require actual local font loading, not just a CSS fallback family.
                            assert page.evaluate("""async () => {
                                await document.fonts.ready;
                                const sans = await document.fonts.load('400 16px "IBM Plex Sans"');
                                const mono = await document.fonts.load('400 16px "IBM Plex Mono"');
                                return sans.length > 0 && mono.length > 0 &&
                                    [...sans, ...mono].every(face => face.status === 'loaded');
                            }""")
                            typography = page.evaluate("""() => ({
                                body: getComputedStyle(document.body).fontFamily,
                                background: getComputedStyle(document.body).backgroundColor,
                                headings: [...document.querySelectorAll('h1,h2,h3,em')].map(
                                    el => [getComputedStyle(el).fontFamily, getComputedStyle(el).fontStyle])
                            })""")
                            assert typography["background"] == "rgb(255, 255, 255)"
                            assert typography["body"].lstrip('"').startswith("IBM Plex Sans")
                            assert all(family.lstrip('"').startswith("IBM Plex Sans") and style == "normal"
                                       for family, style in typography["headings"])
                            assert page.locator("h1 em, h2 em").count() == 0

                            if name == "pilot":
                                if label == "mobile":
                                    page.set_viewport_size({"width": 320, "height": 800})
                                requests = []
                                page.on("request", lambda r: requests.append(r.url))
                                assert page.locator("#review").is_hidden()
                                page.locator("#start").press("Enter")
                                assert page.locator("#attempt a").first.get_attribute("href") == "causal.html"
                                assert page.locator("#attempt a").last.get_attribute("href") == "local.html"
                                page.fill("#comparison", "Example <tag> & test")
                                page.click("#stop")
                                assert page.locator("#stop").is_disabled()
                                page.click("#save")
                                assert "Choose" in page.locator("#message").inner_text()
                                stage = "finished" if label == "desktop" else "comparison"
                                page.select_option("#stage", stage)
                                with page.expect_download() as downloaded:
                                    page.click("#save")
                                report = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
                                assert report["schema"] == "browser-pilot-v1" and report["self_reported"] is True
                                assert report["stage"] == stage and report["elapsed_seconds"] >= 0
                                assert report["notes"]["comparison"] == "Example <tag> & test"
                                assert not [url for url in requests if url.startswith(("http:", "https:"))], requests
                                page.reload()
                                assert page.locator("#intro").is_visible()
                                assert page.locator("#comparison").input_value() == ""
                            elif name == "causal":
                                page.wait_for_selector("#comparison", timeout=7000)
                                assert page.locator("#runs tr").count() == 12
                                assert "114 different" in page.locator("#headline").inner_text()
                                # Check keyboard navigation from the share link into the filter group.
                                page.locator("#share").focus()
                                page.keyboard.press("Tab")
                                first_filter = page.locator("#groups button").first
                                assert first_filter.evaluate("button => document.activeElement === button")
                                page.keyboard.press("Enter")
                                assert first_filter.get_attribute("aria-pressed") == "true"
                                assert page.locator("#grid button:visible").count() == 38
                                page.locator("[data-jump]").first.click()
                                assert "167" in page.locator("#row").inner_text()
                                page.select_option("#left", "128b")
                                assert "100/190" in page.locator("#totals").inner_text()
                                page.route("**/causal.json", lambda route: route.fulfill(body="{}"))
                                page.reload()
                                page.get_by_text("Replay stopped. File digest mismatch", exact=True).wait_for(
                                    state="visible", timeout=7000
                                )
                                assert page.locator("#comparison").is_hidden()
                                page.unroute("**/causal.json")
                                page.reload()
                                page.wait_for_selector("#comparison", timeout=7000)
                            elif name == "local":
                                if label == "mobile":
                                    page.set_viewport_size({"width": 320, "height": 800})
                                exercise_local(page)
                            elif name == "replay":
                                page.locator("#results").wait_for(state="visible", timeout=5000)
                                assert "871 / 899" in page.locator("#accuracy").inner_text()
                                page.locator('[data-cell="4"]').click()
                                page.wait_for_selector('[data-cell="4"][aria-pressed=true]')
                                assert page.locator("#share").get_attribute("href") == "#digits-4"
                                page.locator('nav a[href="#graphwalks"]').click()
                                page.wait_for_selector("#coverage")
                                assert "0.875" in page.locator("#coverage").inner_text()
                                for state, count in (("blocked", 8), ("withheld", 1), ("replayed", 7)):
                                    page.select_option("#filter", state)
                                    assert page.locator("#tasks tr:visible").count() == count
                                page.route("**/replay.json", lambda route: route.fulfill(body="{}"))
                                page.reload()
                                page.get_by_text("Replay stopped.", exact=False).wait_for(timeout=5000)
                                assert page.locator("#results").is_hidden()
                                page.unroute("**/replay.json")
                                page.goto(f"{origin}/replay.html?restore=1#digits-38")
                                page.wait_for_selector('[data-cell="38"][aria-pressed=true]')
                            elif name == "graphwalks":
                                openai = page.locator("#openai-preflight")
                                assert "255,598" in openai.inner_text()
                                assert "355,124" in openai.inner_text()
                                assert "$2.26103" in openai.inner_text()
                                assert "historical preflight was non-generative" in openai.inner_text()
                                campaign = page.locator("#openai-campaign")
                                assert campaign.is_visible()
                                for phrase in ("0.875", "8 graded / 16 selected", "8 context-blocked", "7 / 8", "$11.490975", "No full-cohort mean"):
                                    assert phrase in campaign.inner_text()
                                assert campaign.locator("tbody tr").count() == 8
                                assert campaign.get_by_text("Parser failure; withheld").count() == 1
                                assert campaign.get_by_text("Derived campaign summary (JSON)").get_attribute("href") == "./graphwalks-openai-campaign.json"
                                assert campaign.get_by_text("Original campaign archive").get_attribute("href") == "https://github.com/fraware/model-claim-replay/blob/main/evidence/graphwalks/openai-campaign-paid-evidence-2026-11-24.zip"
                                first_result = page.locator("#openai-result")
                                for phrase in ("All 9 reference nodes recovered", "255,598", "572", "$1.28943", "does not estimate model-wide accuracy"):
                                    assert phrase in first_result.inner_text()
                                assert first_result.get_by_text("Read result summary (JSON)").get_attribute("href") == "./graphwalks-openai-result.json"
                                assert first_result.get_by_text("Original Actions run").get_attribute("href") == "https://github.com/fraware/model-claim-replay/actions/runs/45398852989"
                                assert openai.get_by_text("Read log-derived receipt (JSON)").get_attribute("href") == "./graphwalks-openai-preflight.json"
                                figure = page.locator(".evidence-figure img")
                                assert figure.is_visible()
                                assert figure.evaluate("(img) => img.complete && img.naturalWidth === 1200")
                                assert page.get_by_text("Download figure (SVG)").get_attribute("href") == "./graphwalks-input-feasibility.svg"
                                page.wait_for_function(
                                    "document.querySelectorAll('button.task-dot').length === 200"
                                )
                                assert page.locator("button.task-dot").count() == 200
                                page.locator('button.filter[data-filter="long"]').click()
                                assert page.locator("button.task-dot").count() == 100
                                page.locator('button.filter[data-filter="short"]').click()
                                assert page.locator("button.task-dot").count() == 100
                                page.locator('button.filter[data-filter="all"]').click()
                                page.locator("button.task-dot").first.click()
                                assert "SELECTED SOURCE RECORD" in page.locator("#record").inner_text()

                                # This test used to mock both JSON fetches with
                                # the audit data, silently skipping actual control
                                # rendering. Verify the real control receipt.
                                page.locator(".control-task").wait_for()
                                control = page.locator(".control-task").inner_text()
                                assert "F1 1.000" in control
                                assert "NOT A MODEL SCORE" in control

                                # Wait for the third real, source-bound receipt
                                # and verify the task-level context verdict.
                                page.wait_for_function(
                                    "document.querySelector('#record')?.textContent?.includes('GEMINI INPUT TOKENS / LIVE PROVIDER')"
                                )
                                self_report = page.locator("#record").inner_text()
                                assert "355,124" in self_report
                                assert "WITHIN INPUT LIMIT" in self_report
                                assert "100 prompts fit." in page.locator("#provider").inner_text()

                                page.locator('button.filter[data-filter="long"]').click()
                                page.locator("button.task-dot").first.click()
                                long_text = page.locator("#record").inner_text()
                                assert "1,419,783" in long_text
                                assert "EXCEEDS INPUT LIMIT" in long_text
                                page.locator('button.filter[data-filter="all"]').click()

                                page.locator("#task-search").fill("bfs-row-000100")
                                assert page.locator("button.task-dot").count() == 1
                                page.locator("#task-search").fill("")
                                assert page.locator("button.task-dot").count() == 200

                                # A shared task link must restore the actual selected
                                # record and both asynchronously loaded receipts.
                                page.goto(f"{origin}/graphwalks.html?task=bfs-row-000300#audit")
                                page.wait_for_function(
                                    "document.querySelector('#record')?.textContent?.includes('1,419,783')"
                                )
                                assert "EXCEEDS INPUT LIMIT" in page.locator("#record").inner_text()
                                page.locator(".control-task").wait_for()
                                assert page.locator('button.task-dot[aria-pressed="true"]').get_attribute("data-id") == "bfs-row-000300"
                                assert page.locator(".task-permalink").get_attribute("href") == f"{origin}/graphwalks.html?task=bfs-row-000300#audit"
                                page.locator('button.task-dot[data-id="bfs-row-000100"]').click()
                                assert "?task=bfs-row-000100#audit" in page.url
                                page.reload()
                                page.wait_for_function(
                                    "document.querySelector('#record')?.textContent?.includes('355,124')"
                                )
                                assert "WITHIN INPUT LIMIT" in page.locator("#record").inner_text()
                                page.goto(f"{origin}/graphwalks.html?task=unknown#audit")
                                page.wait_for_function(
                                    "document.querySelector('#task-link-status')?.textContent?.includes('Unknown task ID')"
                                )
                                assert page.locator('button.task-dot[aria-pressed="true"]').count() == 0
                            else:
                                page.wait_for_function(
                                    "document.querySelectorAll('.claim-row').length === 16"
                                )
                                assert page.get_by_role("link", name="Open local checker").get_attribute("href") == "./check.html"
                                assert page.get_by_role("link", name="Report a replay attempt").get_attribute("href") == "https://github.com/fraware/model-claim-replay/issues/new?template=developer-replay-feedback.yml"
                                assert page.request.get(f"{origin}/check.html").ok
                                featured = page.locator(".evidence-plate")
                                assert featured.get_by_text("Download evidence figure (SVG)").get_attribute("href") == "./graphwalks-input-feasibility.svg"
                                assert featured.is_visible()
                                assert "100 of 200 public candidate prompts exceed" in featured.inner_text()
                                assert "1,048,576 tokens" in featured.inner_text()
                                assert "No model generation" in featured.inner_text()
                                campaign = page.locator("#campaign-evidence")
                                assert campaign.is_visible()
                                assert "8 graded of 16 selected" in campaign.inner_text()
                                assert campaign.get_by_text("Inspect campaign evidence").get_attribute("href") == "./graphwalks.html#openai-campaign"
                                first_result = page.locator("#openai-evidence")
                                assert "9 / 9 nodes" in first_result.inner_text()
                                assert first_result.get_by_text("Inspect the model result").get_attribute("href") == "./graphwalks.html#openai-result"
                                assert "publisher-selected cohort is unverified" in featured.inner_text()
                                receipt_url = featured.get_by_text("Download measurements (JSON)").get_attribute("href")
                                assert receipt_url == "./graphwalks-gemini-feasibility.json"
                                receipt_response = page.request.get(f"{origin}/{receipt_url}")
                                assert receipt_response.ok
                                receipt = receipt_response.json()
                                assert receipt["exceeds_provider_input_limit"] == 100
                                assert receipt["candidate_source_task_count"] == 200
                                assert receipt["model_generation_performed"] is False
                                assert featured.get_by_text("Original Actions run").get_attribute("href") == receipt["provider_run"]
                                assert page.get_by_text("Inspect a task over the limit").get_attribute("href") == "./graphwalks.html?task=bfs-row-000300#audit"
                                # Test the no-clipboard fallback, including its
                                # source and non-reproduction qualification.
                                page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: undefined, configurable: true})")
                                page.locator("#copy-finding").click()
                                fallback = page.locator("#finding-copy-fallback")
                                assert fallback.is_visible()
                                copied = fallback.input_value()
                                assert "100 of 200 original public GraphWalks BFS candidate prompts" in copied
                                assert "not model scores" in copied
                                assert "publisher-selected cohort is unverified" in copied
                                assert "https://fraware.github.io/model-claim-replay/graphwalks.html" in copied
                                page.locator(".claim-row").nth(1).click()
                                assert page.locator("#claim-detail").is_visible()
                                page.locator(".filter[data-filter='published']").click()
                                assert page.locator(".claim-row").count() == 15
                                page.locator(".filter[data-filter='all']").click()

                                page.locator("#next-step").click()
                                assert "PASS" in page.locator("#verdict").inner_text()
                                page.locator("#next-step").click()
                                page.locator("#next-step").click()
                                assert "FAIL" in page.locator("#verdict").inner_text()
                                page.locator("#reset-demo").click()
                                assert "0 of 3" in page.locator("#assessed-display").inner_text()

                                page.locator('button.scenario[data-scenario="judge"]').click()
                                assert "COMPARISON BLOCKED" in page.locator("#pair-status-label").inner_text()
                                page.locator('button.scenario[data-scenario="matched"]').click()
                                assert "PAIRED DIAGNOSTIC" in page.locator("#pair-status-label").inner_text()

                            assert not errors, f"{name} browser errors: {errors}"
                            overflow = page.evaluate(
                                "document.documentElement.scrollWidth - innerWidth"
                            )
                            assert overflow <= 1, (
                                f"{name} {label} horizontal overflow: {overflow}px"
                            )
                            page.evaluate("window.scrollTo(0, 0)")
                            page.screenshot(
                                path=str(out / f"{name}-{label}.png"),
                                full_page=True,
                            )
                            print(
                                f"{name} {label}: browser interactions and data "
                                "receipts passed, no JS errors or overflow"
                            )
                        except BaseException:
                            page.screenshot(
                                path=str(out / f"{name}-{label}-failure.png"),
                                full_page=True,
                            )
                            raise
                        finally:
                            page.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main() -> None:
    """CLI entry point with explicit local paths and optional Chromium binary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path("website"))
    parser.add_argument("--out", type=Path, default=Path(".runs/previews"))
    parser.add_argument("--chromium", default=None,
                        help="Optional local Chromium executable path")
    args = parser.parse_args()
    run(args.site, args.out, args.chromium)


if __name__ == "__main__":
    main()
