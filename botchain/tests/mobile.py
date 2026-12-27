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
                page.click("#bc-open")
                page.fill("#bc-code", host.code)
                page.click("#bc-pair")
                page.fill("#bc-pass", host.pw)
                page.fill("#bc-confirm", host.pw)
                page.click("#bc-create")
                page.wait_for_selector("#bc-balance")
                assert page.inner_text("#bc-balance").startswith("1000.")
                assert page.eval_on_selector(
                    "#popup", "e=>e.scrollWidth<=e.clientWidth+1"
                )
                shots = os.getenv("LOCAL_UI_CHECK")
                if shots:
                    page.screenshot(path=str(Path(shots) / (name + ".png")))
                page.click("#bc-receive")
                page.select_option("#bc-policy", "s")
                address = page.inner_text("#bc-address")
                assert address.startswith("botc1-") and len(address) == 98
                page.click("#bc-back")
                page.click("#bc-send")
                page.fill("#bc-to", address)
                page.fill("#bc-amount", "1.25")
                page.click("#bc-review")
                assert address == page.inner_text("#bc-destination")
                page.fill("#bc-pass", host.pw)
                page.click("#bc-sign")
                assert len(page.inner_text("#bc-tx")) == 64
                page.click("#bc-back")
                page.wait_for_selector("#bc-log")
                assert "pending" in page.inner_text("#bc-log")
                page.click("#bc-lock")
                page.wait_for_selector("#bcw", state="detached")
                assert not errors, errors
                page.close()
                print(
                    name,
                    "mobile pairing, policy, receive, review, signing and lock passed",
                )
        browser.close()


if __name__ == "__main__":
    run(sys.argv[1:])
