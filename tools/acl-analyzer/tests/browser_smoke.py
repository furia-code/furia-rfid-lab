"""Optional browser smoke check. Run from project root with PYTHONPATH=. and Playwright installed."""
import json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from furia_acl.gui import make_server
from furia_acl import reader
from furia_acl.reader import read_card
from test_reader import fake_run

reader.find_client=reader.find_port=lambda value=None: "fake"

server=make_server()
thread=threading.Thread(target=server.serve_forever,daemon=True)
thread.start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),headless=True)
        page=browser.new_page(viewport={"width":1440,"height":1050},accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.locator(".result").nth(1).wait_for()
        assert page.locator(".bit").count()==48
        assert page.locator(".mark").evaluate("i => i.complete && i.naturalWidth > 0")
        assert page.locator(".status").all_text_contents()==["VÁLIDA","VÁLIDA"]
        page.locator(".bit").first.click()
        assert page.locator(".bit.selected").count()==2
        assert "complementar" in page.locator(".bitdetail").first.inner_text()
        page.locator("#adjusted").click()
        assert page.locator("#adjusted").get_attribute("aria-pressed")=="true"
        with page.expect_download() as event:
            page.locator("#export").click()
        data=json.loads(Path(event.value.path()).read_text())
        assert len(data["comparison"]["changes"])==4
        page.get_by_role("button",name="Corrompido").click()
        page.get_by_text("INVÁLIDA",exact=True).wait_for()
        assert page.locator("#permissions").is_hidden()
        page.locator(".bit").nth(7).click()
        assert "incompatível" in page.locator(".bitdetail").first.inner_text()
        page.locator("#a").fill("bad")
        assert page.locator("#export").is_disabled()
        page.get_by_role("button",name="Analisar").click()
        page.locator("#message.error").wait_for()
        assert page.locator(".result").count()==0
        page.get_by_role("button",name="Comparar").click()
        page.locator(".result").nth(1).wait_for()
        server.read_card=lambda: read_card(run=fake_run)
        page.locator("#read").click()
        page.locator(".sector").nth(15).wait_for()
        assert page.locator(".sector:disabled").count()==1
        page.locator(".sector").nth(1).click()
        page.get_by_text("Setor 1 do cartão lido.").wait_for()
        assert page.locator(".hex").first.inner_text()=="0F 07 8F"
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors, errors
        browser.close()
    print("Browser smoke: initial compare, 48 bits, selected complement, adjusted view, download, invalid ACL, malformed input, card reading with a fake client, mobile layout: PASS")
finally:
    server.shutdown();server.server_close();thread.join()
