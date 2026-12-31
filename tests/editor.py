"""Drive the real editor, serving the two generated Pages snapshots locally."""
import json
import mimetypes
import os
from pathlib import Path
import shutil
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

WEB, V1 = map(Path, sys.argv[1:3])
V2 = Path(sys.argv[3]) if len(sys.argv) > 3 else None
ORIGIN = "https://compute.test"
COMMUNITY = "https://alexknip-volgastimme.github.io/COMPUTE-community/"


def exercise(browser, mode, width):
    local = mode == "local"
    release = mode == "release"
    page = browser.new_page(viewport={"width": width, "height": 850}, service_workers="block")
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    site = V1 if release else None

    def capture(label):
        if folder := os.getenv("COMMUNITY_SCREENSHOTS"):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=Path(folder) / f"{label}-{width}.png", full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def serve(route):
        url = route.request.url
        path = urlsplit(url).path
        if url.startswith(ORIGIN + "/"):
            file = WEB / path.lstrip("/")
        elif url.startswith(COMMUNITY):
            requests.append(path)
            if site is None:
                return route.fulfill(json={"format": 1, "modules": []}, headers={"Access-Control-Allow-Origin": "*"})
            if site == "error":
                return route.abort()
            if site == "invalid":
                return route.fulfill(json={"format": 2}, headers={"Access-Control-Allow-Origin": "*"})
            file = site / path.removeprefix(urlsplit(COMMUNITY).path)
        else:
            return route.abort()
        if not file.is_file():
            return route.abort()
        data = file.read_bytes()
        if mode == "rehearsal" and path == "/demo-pedal.js":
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
    button = page.get_by_role("button", name="Community α", exact=True)
    official = page.get_by_role("button", name="Official", exact=True)
    refresh = page.locator("#library-refresh")
    inventory = page.locator("#library-filter")
    count = page.locator("#library-count")
    empty = page.locator("#community-empty")
    status = page.locator("#community-status")
    submit = page.get_by_role("link", name="Submit an effect")
    guide = page.get_by_role("link", name="Developer guide")
    search = page.locator("#library-search")
    chain = page.locator("article.tile").all_text_contents()
    expect(official).to_have_attribute("aria-pressed", "true")
    expect(inventory).to_have_value("compute")
    assert not requests

    def action(name):
        return row.get_by_role("button", name=name, exact=True)

    def uninstall():
        action("Uninstall").click()
        page.locator("#memory-menu").get_by_text("Delete", exact=True).click()

    if release:
        button.click()
        total = len(json.loads((V1 / "modules/catalog.json").read_bytes())["modules"])
        expect(count).to_have_text(f"{total} effect" if total == 1 else f"{total} effects")
        expect(rows.locator(".package-row")).to_have_count(total)
        sfx = rows.locator("section").filter(has=page.get_by_role("heading", name="SFX", exact=True))
        row = sfx.locator(".package-row").filter(has=page.get_by_text("FRAMESYNTH", exact=True))
        expect(submit).to_be_visible()
        expect(guide).to_be_hidden()
        row.locator("summary").click()
        expect(row).to_contain_text("Developer · Alex Knip")
        expect(row).to_contain_text("V3")
        expect(row).to_contain_text("State")
        expect(row.locator("a")).to_have_attribute("href",
            "https://github.com/alexknip-volgastimme/COMPUTE-community/tree/main/effects/framesynth")
        action("Install").click()
        expect(row).to_contain_text("Installed V3")
        row.locator("summary").click()
        expect(row.locator("details")).to_have_attribute("open", "")
        capture("framesynth")
        action("Reinstall").click()
        expect(row.locator("details")).not_to_have_attribute("open", "")
        row.locator("summary").click()
        uninstall()
        expect(action("Install")).to_be_enabled()
        action("Install").click()
        expect(row).to_contain_text("Installed V3")
        official.click()
        expect(rows).to_contain_text("SCHWARZLOCH")
        expect(rows).not_to_contain_text("FRAMESYNTH")
        button.click()
        expect(row).to_contain_text("Installed V3")
        assert chain == page.locator("article.tile").all_text_contents()
        action("Add").click()
        expect(page.locator("#add-module")).to_have_value(str(0x60000001))
        page.locator("#add-apply").click()
        expect(page.locator("article.sel .tsel")).to_contain_text("FRAMESYNTH")
        page.locator("article.sel .tsel").click()
        expect(page.locator("#block h2")).to_have_text("FRAMESYNTH")
        expect(page.locator("#block")).to_contain_text("FOLLOW")
        capture("chain")
    elif not local:
        search.fill("SCHWARZLOCH")
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(inventory).to_have_value("all")
        expect(search).to_have_value("")
        expect(empty).to_be_visible()
        expect(count).to_have_text("0 effects")
        expect(submit).to_be_visible()
        expect(guide).to_be_visible()
        expect(page.locator("#library-update-all")).to_be_disabled()
        capture("empty")
        for site in ("error", "invalid"):
            refresh.click()
            expect(status).to_contain_text("unavailable")
            expect(empty).to_be_hidden()
            expect(refresh).to_be_enabled()
            official.click()
            expect(search).to_have_value("SCHWARZLOCH")
            expect(inventory).to_have_value("compute")
            expect(rows).to_contain_text("SCHWARZLOCH")
            expect(status).to_be_hidden()
            button.click()
            expect(status).to_contain_text("unavailable")
        site = V1
        refresh.click()
        row = rows.locator(".package-row").filter(has_text="TEST TRIM")
        expect(submit).to_be_visible()
        expect(guide).to_be_hidden()
        expect(count).to_have_text("1 effect")
        inventory.select_option("new")
        expect(rows.locator("h3")).to_have_text("2026-01-01")
        inventory.select_option("all")
        expect(row).to_be_visible()
        expect(rows).not_to_contain_text("SCHWARZLOCH")
        expect(rows.locator("h3")).to_have_text("Other")
        search.fill("absent")
        expect(row).to_be_hidden()
        expect(count).to_have_text("0 effects")
        expect(empty).to_be_hidden()
        search.fill("studio Δ")
        expect(row).to_be_visible()
        search.fill("")
        row.locator("summary").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        expect(row).to_contain_text("A stereo level control")
        expect(row).to_contain_text("State")
        expect(row.locator("a")).to_have_attribute("href", json.loads((site / "modules/catalog.json").read_bytes())["modules"][0]["project"])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        capture("test-trim")
        action("Install").click()
        expect(row.locator(".package-name")).to_contain_text("Installed")
        page.get_by_role("button", name="Official", exact=True).click()
        expect(rows).to_contain_text("SCHWARZLOCH")
        expect(row).to_have_count(0)
        site = V2
        button.click()
        expect(action("Update")).to_be_enabled()
        expect(row).to_contain_text("Installed V1")
        expect(page.locator("#library-update-all")).to_have_text("Update all (1)")
        page.locator("#library-filter").select_option("updates")
        action("Update").click()
        expect(action("Repair")).to_be_enabled()
        action("Repair").click()
        page.locator("#library-filter").select_option("installed")
        expect(row.locator(".package-name")).to_contain_text("Installed")
        row.locator("summary").click()
        expect(row.locator("details")).to_contain_text("V2")
        site = None
        refresh.click()
        expect(empty).to_be_visible()
        expect(row).to_contain_text("Installed V2")
        expect(action("Add")).to_be_enabled()
        expect(action("Reinstall")).to_be_hidden()
        assert chain == page.locator("article.tile").all_text_contents()
        row.locator("summary").click()
        uninstall()
        expect(row).to_be_hidden()
        site = V2
        refresh.click()
        inventory.select_option("available")
        expect(action("Install")).to_be_enabled()
        assert sum(path.endswith("-v2.llfx") for path in requests) == 2
    else:
        expect(button).to_be_visible()
        page.locator("#library-refresh").click()
        expect(page.locator("#library-refresh")).to_be_enabled()
        assert not requests
        # A local import can show attribution without any online source.
        page.get_by_text("Import LLFX / NAM", exact=True).click()
        page.locator("#library-file").set_input_files(V1 / "modules/test-trim-v1.llfx")
        page.locator("#library-local").click()
        page.locator("#memory-menu").get_by_text("Install", exact=True).click()
        button.click()
        inventory.select_option("installed")
        row = rows.locator(".package-row").filter(has_text="TEST TRIM")
        row.locator("summary").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        expect(rows).not_to_contain_text("SCHWARZLOCH")
        page.reload()
        expect(page.locator("#state")).to_have_text("DEMO · Virtual pedal connected")
        button.click()
        inventory.select_option("installed")
        row.locator("summary").click()
        row.get_by_role("button", name="Read file info").click()
        expect(row).to_contain_text("Developer · Studio Δ")
        assert all(path.endswith("catalog.json") for path in requests)
    assert not errors, errors
    page.close()
    print("PASS", width, mode)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    if V2 is None:
        for width in (1280, 375):
            exercise(browser, "release", width)
    else:
        exercise(browser, "local", 1280)
        for width in (1280, 375):
            exercise(browser, "rehearsal", width)
    browser.close()
