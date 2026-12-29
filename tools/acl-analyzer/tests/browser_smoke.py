"""Optional browser smoke check. Run from project root with PYTHONPATH=. and Playwright installed."""
import json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from furia_acl.gui import make_server
from furia_acl import reader
from furia_acl.reader import ReaderError, read_card
from test_reader import OTHER_UID, UID, fake_output, fake_run

SPACED=" ".join(UID[i:i+2] for i in range(0,8,2))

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
        assert "SINTÉTICO" in page.locator("#origin").inner_text()
        # First synthetic card: masked UID, reveal, sector view.
        server.read_card=lambda: read_card(run=fake_run)
        page.locator("#read").click()
        page.locator("#sectors .sector").nth(15).wait_for()
        assert page.locator("#sectors .sector:disabled").count()==1
        assert page.locator("#uid").inner_text()=="•• •• •• ••"
        assert SPACED not in page.content()
        page.locator("#reveal").click()
        page.get_by_text(SPACED).wait_for()
        page.locator("#reveal").click()
        assert page.locator("#uid").inner_text()=="•• •• •• ••"
        page.locator("#sectors .sector").nth(1).click()
        page.get_by_text("Setor 1 do cartão lido.").wait_for()
        assert page.locator(".hex").first.inner_text()=="0F 07 8F"
        assert "FÍSICO" in page.locator("#origin").inner_text()
        assert page.locator("#a").input_value()=="FF0780"
        # Second card, comparison and anonymized export.
        server.read_card=lambda: read_card(run=lambda c,p,cmds: fake_output(cmds,uid=OTHER_UID,locked=()).replace("0F 07 8F","FF 07 80"))
        page.locator("#read").click()
        page.locator("#uidchange",has_text="UID diferente").wait_for()
        page.locator("#read:not([disabled])").wait_for()
        for i in (0,1):
            page.locator("#entries input").nth(i).check()
        page.locator("#compare").click()
        page.locator("#comparison .sector").nth(15).wait_for()
        assert "UIDs diferentes" in page.locator("#comparemessage").inner_text()
        page.locator("#comparison .sector").nth(1).click()
        assert page.locator(".result").count()==2
        with page.expect_download() as event:
            page.locator("#export").click()
        text=Path(event.value.path()).read_text()
        assert json.loads(text)["anonymized"] and json.loads(text)["source"]=="physical"
        assert not any(u in text.replace(" ","") for u in (UID,OTHER_UID)) and '"time"' not in text
        if os.environ.get("SMOKE_SHOTS"):
            page.evaluate("scrollTo(0,0)")
            page.screenshot(path=os.environ["SMOKE_SHOTS"]+"/compare.png",full_page=True)
        # A failed reading removes every previous result.
        def no_card(): raise ReaderError("no_card")
        server.read_card=no_card
        page.locator("#read").click()
        page.locator("#readmessage.error").wait_for()
        page.locator("#read:not([disabled])").wait_for()
        assert page.locator("#identity").is_hidden() and page.locator("#uid").inner_text()==""
        assert page.locator(".sector").count()==0 and page.locator(".result").count()==0
        assert page.locator("#export").is_disabled()
        assert page.locator("#entries tr").count()==3
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#clearhistory").click()
        page.get_by_text("Histórico apagado da memória.").wait_for()
        assert page.locator("#history").is_hidden()
        assert not errors, errors
        browser.close()
    print("Browser smoke: initial compare, 48 bits, selected complement, adjusted view, download, invalid ACL, malformed input, card identification, UID masking, history, comparison, anonymized export and failed reading with a fake client, mobile layout: PASS")
finally:
    server.shutdown();server.server_close();thread.join()
