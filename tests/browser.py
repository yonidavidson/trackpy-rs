"""Exercise the site in a real browser, locally or after deployment."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url=sys.argv[1] if len(sys.argv)>1 else "http://localhost:8000/"
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chrome")
    for width,height in [(1440,920),(390,844),(320,720),(810,1080)]:
        page=browser.new_page(viewport=dict(width=width,height=height),reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url)
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        expect(page.locator("#engine")).to_have_text("Rust · WebAssembly")
        expect(page.locator("#research article a")).to_have_count(3)
        expect(page.locator("#msd")).to_have_text("0.393 px²")
        page.locator('[data-pixels="4"]').click()
        expect(page.locator("#msd")).to_have_text("0.491 px²")
        expect(page.locator("#pairs")).to_have_text("447")
        expect(page.locator("#histogram circle")).to_have_count(5)
        page.locator('[data-pixels="2"]').click()
        expect(page.locator("#pairs")).to_have_text("442")
        expect(page.locator("#histogram circle")).to_have_count(0)
        expect(page.locator("#step")).to_have_text("No shared ID")
        if width in (1440,390):
            page.locator("#motion").click()
            expect(page.locator("#motion")).to_have_attribute("aria-label","Pause particle animation")
            page.locator("#watch").click()
            page.wait_for_function("document.querySelector('video').currentTime > 0")
            assert page.locator('video').evaluate('v=>v.duration')==136
            page.locator('#chapter').select_option('96')
            page.wait_for_function("document.querySelector('video').currentTime >= 96")
            page.keyboard.press('Escape')
            expect(page.locator("dialog")).not_to_be_visible()
            page.wait_for_function("document.querySelector('video').paused")
            page.locator('#memory').fill('3')
            expect(page.locator("#change")).to_have_text("48 → 48")
            expect(page.locator("#step")).to_have_text("2.06% of field width")
            expect(page.locator("#trace.joined i")).to_have_count(5)
            page.locator('#memory').fill('5')
            expect(page.locator("#total")).to_have_text('60')
            page.locator('#radius').fill('20')
            expect(page.locator('#change')).not_to_have_text("48 → 48")
            expect(page.locator(".strip.split")).to_be_visible()
            page.locator('#reset').click()
            for i in range(3):
                page.locator('#gap').select_option(str(i))
                page.locator('#replay').click()
                expect(page.locator('#play')).to_have_attribute('aria-label','Pause simulation')
                page.locator('#frame').fill(str((77,116,141)[i]))
                expect(page.locator('#focus')).to_contain_text("Missing")
            with page.expect_download() as info:
                page.locator('#save').click()
            assert len(Path(info.value.path()).read_text().splitlines())==10791
            page.locator('[data-dim="3"]').click()
            expect(page.locator('#speed')).to_have_text("8.2×")
            page.locator('[data-dim="2"]').click()
            expect(page.locator('#speed')).to_have_text("14.5×")
        page.locator('[data-rbc="32"]').click()
        expect(page.locator("#rbc-recall")).to_have_text("99.98%")
        expect(page.locator("#rbc-missed")).to_have_text("1")
        page.locator('[data-rbc="48"]').click()
        expect(page.locator("#plain-n")).to_have_text("5,219")
        page.locator('[data-rbc="16"]').click()
        expect(page.locator("#rbc-wrong")).to_have_text("27")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if width==320:
            page.route('**/linker.js',lambda route:route.abort())
            page.reload()
            expect(page.locator('#engine')).to_contain_text("Saved runs")
            page.locator('#memory').select_option('5')
            expect(page.locator('#total')).to_have_text("60")
        page.goto(url+'guide.html')
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        page.close()
        print(width, "passed")
    browser.close()
