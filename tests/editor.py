"""Drive the real editor, serving the two generated Pages snapshots locally."""
import json
import mimetypes
from pathlib import Path
import shutil
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

WEB, V1, V2 = map(Path, sys.argv[1:])
ORIGIN = "https://compute.test"
COMMUNITY = "https://alexknip-volgastimme.github.io/COMPUTE-community/"


def exercise(browser, enabled, width):
    page = browser.new_page(viewport={"width": width, "height": 850}, service_workers="block")
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    site = V1

    def serve(route):
        url = route.request.url
        path = urlsplit(url).path
        if url.startswith(ORIGIN + "/"):
            file = WEB / path.lstrip("/")
        elif url.startswith(COMMUNITY):
            requests.append(path)
            file = site / path.removeprefix(urlsplit(COMMUNITY).path)
        else:
            return route.abort()
        if not file.is_file():
            return route.abort()
        data = file.read_bytes()
        if enabled and path == "/editor.js":
            assert b"const communityEnabled=false;" in data
            data = data.replace(b"const communityEnabled=false;", b"const communityEnabled=true;")
        if enabled and path == "/demo-pedal.js":
            # Simulate one damaged generation in the virtual directory.
            data = data.replace(b"m.generation=++this.generation;", b"""
              if (m.id===0x60000000 && m.version===2 && !this.injected) {
                this.injected=true; m.damage=1;
              }
              m.generation=++this.generation;""").replace(b"u32(m.generation),0,...m.tag", b"u32(m.generation),m.damage||0,...m.tag")
        route.fulfill(body=data, headers={"Access-Control-Allow-Origin": "*"},
                      content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")

    page.route("**/*", serve)
    page.goto(ORIGIN + "/editor.html?demo=1#library")
    expect(page.locator("#state")).to_have_text("DEMO · Virtual pedal connected")
    rows = page.locator("#library-online")
    expect(rows).to_contain_text("SCHWARZLOCH")
    button = page.get_by_role("button", name="Community", exact=True)
    assert not requests
    if enabled:
        button.click()
        row = rows.locator(".package-row").filter(has_text="TEST TRIM")
        expect(row).to_be_visible()
        expect(rows).not_to_contain_text("SCHWARZLOCH")
        expect(rows.locator("h3")).to_have_text("Other")
        search = page.locator("#library-search")
        search.fill("absent")
        expect(row).to_be_hidden()
        search.fill("studio Δ")
        expect(row).to_be_visible()
        search.fill("")
        row.locator("summary").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        expect(row).to_contain_text("A stereo level control")
        expect(row).to_contain_text("State")
        expect(row.locator("a")).to_have_attribute("href", json.loads((site / "modules/catalog.json").read_bytes())["modules"][0]["project"])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        def action(name):
            return row.get_by_role("button", name=name, exact=True)
        action("Install").click()
        expect(row.locator(".package-name")).to_contain_text("Installed")
        page.get_by_role("button", name="Official", exact=True).click()
        expect(rows).to_contain_text("SCHWARZLOCH")
        expect(row).to_have_count(0)
        site = V2
        button.click()
        expect(action("Update")).to_be_enabled()
        page.locator("#library-filter").select_option("updates")
        action("Update").click()
        expect(action("Repair")).to_be_enabled()
        action("Repair").click()
        page.locator("#library-filter").select_option("installed")
        expect(row.locator(".package-name")).to_contain_text("Installed")
        row.locator("summary").click()
        expect(row.locator("details")).to_contain_text("V2")
        action("Uninstall").click()
        page.locator("#memory-menu").get_by_text("Delete", exact=True).click()
        expect(row).to_be_hidden()
        page.locator("#library-filter").select_option("available")
        expect(action("Install")).to_be_enabled()
        assert sum(path.endswith("-v2.llfx") for path in requests) == 2
    else:
        expect(button).to_have_count(0)
        page.locator("#library-refresh").click()
        expect(page.locator("#library-refresh")).to_be_enabled()
        assert not requests
        # A local import can show attribution without any online source.
        page.get_by_text("Import LLFX / NAM", exact=True).click()
        page.locator("#library-file").set_input_files(V1 / "modules/test-trim-v1.llfx")
        page.locator("#library-local").click()
        page.locator("#memory-menu").get_by_text("Install", exact=True).click()
        page.locator("#library-filter").select_option("installed")
        row = rows.locator(".package-row").filter(has_text="TEST TRIM")
        row.locator("summary").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        expect(rows.locator(".package-row").filter(has_text="SCHWARZLOCH")).not_to_contain_text("Developer")
        page.reload()
        expect(page.locator("#state")).to_have_text("DEMO · Virtual pedal connected")
        page.locator("#library-filter").select_option("installed")
        row.locator("summary").click()
        row.get_by_role("button", name="Read file info").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        assert not requests
    assert not errors, errors
    page.close()
    print("PASS", width, "install/update/repair/uninstall" if enabled else "disabled, no requests")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for mode, viewport in [(False, 1280), (True, 1280), (True, 375)]:
        exercise(browser, mode, viewport)
    browser.close()
