"""Exercise real playback, edits, confirmation and downloads in Chromium."""
import argparse
import functools
import http.server
import json
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = json.loads((ROOT / "demo/cenarios.json").read_text(encoding="utf-8"))
EDITS = {
    "ambiguo": {"responsavel": "Equipe Azul", "prazo": "2026-12-16"},
    "incompleto": {"prazo": "2026-12-19"},
    "schema": {"quantidade": 3},
}


def verify(browser, url, mobile, evidence):
    settings = {
        "viewport": {"width": 390, "height": 844} if mobile else {"width": 1440, "height": 940},
        "is_mobile": mobile, "has_touch": mobile, "reduced_motion": "reduce",
    }
    if evidence and not mobile:
        settings.update(record_video_dir=evidence, record_video_size={"width": 1280, "height": 800})
    context = browser.new_context(**settings)
    page = context.new_page()
    page_errors, requests = [], []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    response = page.goto(url, wait_until="load")
    assert response.ok
    assert page.title() == "Voice Intake Lab | Applied AI Portfolio"
    expect(page.locator(".scenario")).to_have_count(5)
    if evidence and not mobile:
        page.wait_for_timeout(900)
    for scenario in SCENARIOS:
        identifier = scenario["id"]
        page.locator(f"[data-scenario={identifier}]").click()
        assert page.locator("#transcript").text_content() == scenario["transcript"]
        page.wait_for_function("() => document.querySelector('audio').readyState >= 2")
        page.locator("#audio").evaluate("audio => audio.play()")
        page.wait_for_function("() => document.querySelector('audio').currentTime > 0.025")
        page.locator("#audio").evaluate("audio => audio.pause()")
        expect(page.locator("#confirm")).to_be_disabled()
        expect(page.locator("#export")).to_be_disabled()
        expected = {**scenario["draft"], **EDITS.get(identifier, {})}
        if identifier in EDITS:
            expect(page.locator("#status")).to_contain_text("Exportação bloqueada")
            if evidence and identifier == "ambiguo":
                page.screenshot(path=evidence / f"{'mobile' if mobile else 'desktop'}-bloqueio.jpg",
                                full_page=True)
            page.locator("#draft").fill(json.dumps(expected, ensure_ascii=False, indent=2))
        expect(page.locator("#status")).to_contain_text("JSON válido")
        page.locator("#reviewed").check()
        page.locator("#confirm").click()
        expect(page.locator("#status")).to_have_text("Registro confirmado")
        with page.expect_download() as download:
            page.locator("#export").click()
        assert download.value.suggested_filename == f"voice-intake-{identifier}.json"
        assert json.loads(download.value.path().read_text(encoding="utf-8")) == expected
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if evidence and identifier in {"reuniao", "ambiguo"}:
            name = f"{'mobile' if mobile else 'desktop'}-{identifier}.jpg"
            page.screenshot(path=evidence / name, full_page=True)
        if evidence and not mobile:
            page.wait_for_timeout(950)
        page.locator("#draft").fill(json.dumps(expected) + " ")
        expect(page.locator("#export")).to_be_disabled()

    assert not page_errors, page_errors
    host = urlsplit(url).netloc
    assert all(urlsplit(item).netloc == host for item in requests if not item.startswith("blob:"))
    assert not context.cookies()
    assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
    video = page.video
    context.close()
    if video:
        video.save_as(evidence / "voice-intake-demo.webm")
        video.delete()
    print(f"{'mobile' if mobile else 'desktop'}: 5 scenarios, 5 audio playbacks, 5 verified exports PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url")
    parser.add_argument("--browser")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = args.url or f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=args.browser, chromium_sandbox=True)
                verify(browser, url, False, args.evidence)
                verify(browser, url, True, args.evidence)
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
