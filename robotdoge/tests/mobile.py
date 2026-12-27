"""Mobile viewport acceptance on loopback with a fresh robot for each product."""

from swarm import ExitStack, Host, Path, PRODUCTS, sys, tempfile
import os
from playwright.sync_api import sync_playwright


def run(exes):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH", "/usr/bin/chromium"),
            args=["--enable-unsafe-swiftshader"],
        )
        for name, exe in zip(PRODUCTS, exes, strict=True):
            with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
                host = Host(stack, exe, Path(tmp), name)
                page = browser.new_page(
                    viewport={"width": 390, "height": 844},
                    has_touch=True,
                    is_mobile=True,
                )
                errors = []
                page.on("pageerror", lambda e: errors.append(e.name))
                page.set_default_timeout(8000)
                page.goto(host.origin + "/#" + host.key)
                page.wait_for_function(
                    "document.getElementById('link').textContent==='Paired'"
                )
                page.click("#apps")
                page.click("#rd-open")
                page.fill("#rd-code", host.code)
                page.click("#rd-pair")
                page.fill("#rd-pass", host.pw)
                page.fill("#rd-confirm", host.pw)
                page.click("#rd-create")
                page.wait_for_selector("#rd-balance")
                assert page.inner_text("#rd-balance").startswith("1000.")
                assert page.eval_on_selector(
                    "#popup", "e=>e.scrollWidth<=e.clientWidth+1"
                )
                shots = os.getenv("LOCAL_UI_CHECK")
                if shots:
                    page.screenshot(path=str(Path(shots) / (name + ".png")))
                page.click("#rd-receive")
                page.select_option("#rd-policy", "s")
                address = page.inner_text("#rd-address")
                assert address.startswith("rdpq1-") and len(address) == 98
                page.click("#rd-back")
                page.click("#rd-send")
                page.fill("#rd-to", address)
                page.fill("#rd-amount", "1.25")
                page.click("#rd-review")
                assert address == page.inner_text("#rd-destination")
                page.fill("#rd-pass", host.pw)
                page.click("#rd-sign")
                assert len(page.inner_text("#rd-tx")) == 64
                page.click("#rd-back")
                page.wait_for_selector("#rd-log")
                assert "pending" in page.inner_text("#rd-log")
                page.click("#rd-lock")
                page.wait_for_selector("#rdw", state="detached")
                assert not errors, errors
                page.close()
                print(
                    name,
                    "mobile pairing, policy, receive, review, signing and lock passed",
                )
        browser.close()


if __name__ == "__main__":
    run(sys.argv[1:])
