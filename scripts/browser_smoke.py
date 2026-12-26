"""Real Chromium smoke test of the local synthetic investigation UI."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx


def main():
    from playwright.sync_api import expect, sync_playwright

    with tempfile.TemporaryDirectory() as directory:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        env = dict(os.environ, PDIE_PROVIDER="mock", PDIE_DATABASE=str(Path(directory) / "lab.db"))
        env.pop("PDIE_INVESTIGATION_WEB", None)
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "engine.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            env=env,
        )
        try:
            for _ in range(100):
                try:
                    if httpx.get(url + "/ready", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            else:
                raise RuntimeError("local server not ready")
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url)
                expect(page.locator("#volume")).to_contain_text("2,400")
                page.get_by_role("link", name="AI Performance Investigation").click()
                expect(page.locator("#objective")).to_contain_text("reactive")
                expect(page.locator("#marks")).to_contain_text("+12")
                page.locator("#imported-panel > summary").click()
                expect(page.locator("#imported-source")).to_contain_text("import v1")
                page.locator("#include-strength").check()
                page.locator("#submit").click()
                expect(page.locator("#comparison article")).to_have_count(1)
                expect(page.locator("#comparison")).to_contain_text("COMPLETED")
                expect(page.locator("#comparison")).to_contain_text("get imported strength session")
                page.locator("#mode").select_option("simulated")
                page.locator("#submit").click()
                expect(page.locator("#comparison article")).to_have_count(2)
                expect(page.locator("#comparison")).to_contain_text("Scripted hypotheses")
                page.locator("summary", has_text="Correct a synthetic observation").click()
                page.locator("#reading").select_option("w1.squat")
                page.locator("#value").fill("101")
                page.locator("#save").click()
                expect(page.locator("#comparison")).to_contain_text("Outdated")
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.locator("#profile").focus()
                page.keyboard.press("Tab")
                expect(page.locator("#start")).to_be_focused()
                assert not errors, errors
                browser.close()
            print(
                "Chromium: decision page, investigation, attachment, comparison, revision and mobile passed"
            )
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    main()
