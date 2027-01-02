"""在临时浏览器中测试手机货架、逐款切换及断网后的原图回退。"""
import base64
import hashlib
import os
import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PACKS = {"snake": "食蛇者", "ryu": "龙如", "ds": "搁浅", "va": "酒保", "lucy": "Lucy", "village": "八尺夫人"}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def picture(name):
    return (ROOT / "assets" / (name + ".webp")).read_bytes()


def check(browser, origin):
    page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                            is_mobile=True, reduced_motion="reduce")
    page.set_default_timeout(120_000)
    errors = []
    font_paths = set()

    def reject_external(route):
        errors.append("外部请求 " + route.request.url)
        route.abort()

    def response(r):
        if r.status >= 400:
            errors.append(f"{r.status} {r.url}")
            print(errors[-1], flush=True)
        if r.url.split("?", 1)[0].endswith(".woff2"):
            font_paths.add(r.url.split("?", 1)[0].removeprefix(origin))

    # 限定到本机测试站点，外部字体服务不可用时也必须能完成印刷。
    page.context.route(re.compile(r"^https?://(?!" + re.escape(origin.split("://", 1)[1]) + ")"), reject_external)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("response", response)
    page.on("console", lambda msg: print(msg.text[:200]) if msg.type == "error" else None)

    def ready(theme):
        page.wait_for_function("""id => window.ember?.ready && !ember.acting && ember.theme === id
          && !document.body.classList.contains('loading') && !document.querySelector('.shelf')
          && document.querySelector('#stage canvas.on') && !document.querySelector('#app').inert""", arg=theme)
        assert page.evaluate("!ember.renderer.getContext().isContextLost() && ember.mode === 'pack'")
        assert page.evaluate("document.documentElement.dataset.theme") == theme
        # 横盒使用已印好的纹理，单独冷启动时无需加载印刷字体。
        expected = set() if theme == "village" else {"Gothic", "Title", "Num", "Code"}
        if theme == "village":
            assert page.evaluate("!!ember.crate && ember.cigs.length === 20")
            assert page.get_by_role("button", name="音量", exact=True).count() == 1
        if theme == "snake":
            expected.add("Slab")
        loaded = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        assert expected.issubset(loaded), (theme, loaded)
        assert not errors, errors

    def tap(name):
        page.get_by_role("button", name=name, exact=True).tap()

    def check_front():
        # 预热时即使 WebGL 上下文正常，用户看到的也可能是黑屏。直接检查合成后的酒保盒正面。
        page.locator("#load").wait_for(state="detached")
        page.wait_for_function("getComputedStyle(document.querySelector('#stage canvas.on')).opacity === '1'")
        png = page.screenshot(clip={"x": 110, "y": 220, "width": 170, "height": 320})
        assert page.evaluate("""async image => {
          const img = new Image();
          img.src = 'data:image/png;base64,' + image;
          await img.decode();
          const ctx = document.createElement('canvas').getContext('2d');
          ctx.drawImage(img, 0, 0, 16, 16);
          const pixels = ctx.getImageData(0, 0, 16, 16).data;
          return pixels.some((v, i) => i % 4 === 2 && v > 80);
        }""", base64.b64encode(png).decode()), "酒保款首屏未显示烟盒正面"

    def shelf(absent=0):
        tap("选烟盒")
        page.wait_for_function("""absent => document.querySelector('.shelf')?.getAnimations()
          .some(a => a.playState === 'finished') && document.querySelectorAll('.slot.absent').length === absent""",
                               arg=absent)
        assert page.locator(".slot").count() == len(PACKS)
        assert page.locator(".slot.flat").count() == 1
        assert page.locator(".slot.flat").evaluate("""s => {
          const p = s.querySelector('.pack').getBoundingClientRect(), r = s.getBoundingClientRect();
          const previous = s.previousElementSibling.getBoundingClientRect();
          return Math.abs(p.width / p.height - 12.4 / 6.6) < .01
            && Math.abs(p.left + p.right - r.left - r.right) < 1 && previous.bottom <= r.top + 1;
        }""")
        assert page.locator(".slot img").count() == len(PACKS) * 3
        assert page.evaluate("""[...document.querySelectorAll('.slot img')].every(
          m => m.complete && m.naturalWidth && m.naturalHeight)""")

    def select(theme):
        tap(PACKS[theme])
        ready(theme)
        assert page.evaluate("JSON.parse(localStorage['ember-pocket.pack']).theme") == theme
        print("已切换", theme, "离线" if page.evaluate("!navigator.onLine") else "在线", flush=True)

    def lighter():
        tap("打火机")
        page.wait_for_function("ember.mode === 'lighter' && !ember.acting && ember.zip.group.visible")
        tap("返回")
        page.wait_for_function("ember.mode === 'pack' && !ember.acting")

    def lucy_seals():
        tap("外观")
        group = page.get_by_role("group", name="封条", exact=True)
        group.wait_for()
        choices = {"主题": "theme", "红": "red", "紫": "violet", "金": "gold", "黑": "deep"}
        assert group.locator("button").evaluate_all("bs => bs.map(b => b.ariaLabel || b.getAttribute('aria-label'))") == list(choices)
        for label, value in choices.items():
            button = group.get_by_role("button", name=label, exact=True)
            button.tap()
            page.wait_for_function("""k => ember.cfg.tape === k &&
              JSON.parse(localStorage['ember-pocket.pack']).packs.lucy.cfg.tape === k""", arg=value)
            assert button.get_attribute("aria-pressed") == "true"
        tap("收起")
        page.locator(".sheet-wrap").wait_for(state="detached")

    # 无效存档不应留下额外的货架格子、错图或无法启动的场景。
    page.add_init_script("""if (!localStorage['ember-pocket.pack'])
      localStorage['ember-pocket.pack'] = JSON.stringify({theme:'invalid', packs:{invalid:{}}});""")
    page.goto(origin, wait_until="domcontentloaded")
    ready("ds")
    assert page.title() == "Ember Pocket"
    lighter()
    shelf()
    select("snake")
    assert font_paths == {"fonts/code.woff2", "fonts/gothic.woff2", "fonts/num.woff2",
                          "fonts/title.woff2", "assets/snake/slab.woff2"}, font_paths
    print("站内五个字体文件均已载入", flush=True)
    lighter()
    shelf()
    select("ds")
    assert page.evaluate("!('invalid' in JSON.parse(localStorage['ember-pocket.pack']).packs)")

    # 将旧版分开缓存的图片替换为等长坏文件，并模拟当前款的自定义截图解码失败。
    for name in ["shelf", "shade", *("pack-" + p for p in PACKS)]:
        data = picture(name)
        path = "assets/" + name + ".webp?v=" + hashlib.sha1(data).hexdigest()[:8]
        page.evaluate("""async ([path, size]) => {
          const cache = await caches.open('ember-pocket');
          await cache.put(path, new Response(new Uint8Array(size), {headers: {'content-type': 'image/webp'}}));
        }""", [path, len(data)])
    page.context.set_offline(True)
    page.wait_for_function("!navigator.onLine")
    page.evaluate("() => { window.realLook = ember.look; ember.look = () => 'data:,'; }")
    uncached = [theme for theme in PACKS if theme not in ("snake", "ds")]
    shelf(absent=len(uncached))
    images = page.locator(".slot").evaluate_all("""slots => slots.map(s =>
      [s.disabled, ...Array.from(s.querySelectorAll('img'), m => m.src)])""")
    for theme, (disabled, shade, cover, overlay) in zip(PACKS, images):
        assert disabled == (theme in uncached)
        assert base64.b64decode(cover.split(",")[1]) == picture("pack-" + theme), theme
        assert overlay == cover
        assert base64.b64decode(shade.split(",")[1]) == picture("shade")
    wood = page.locator(".wood").evaluate("el => el.style.backgroundImage")
    assert base64.b64encode(picture("shelf")).decode() in wood
    select("snake")
    page.evaluate("() => { ember.look = window.realLook; }")
    page.context.set_offline(False)
    page.wait_for_function("navigator.onLine")
    for theme in uncached:
        shelf()
        select(theme)
        if theme == "va":
            check_front()
            page.reload(wait_until="domcontentloaded")
            ready("va")
            check_front()
        lighter()
        if theme == "lucy":
            lucy_seals()
            page.reload(wait_until="domcontentloaded")
            ready("lucy")
            assert page.evaluate("ember.cfg.tape === 'deep'")
    page.reload(wait_until="domcontentloaded")
    ready("village")
    assert page.evaluate("ember.stage === 0 && ember.crate.film.root.visible")
    page.context.set_offline(True)
    page.wait_for_function("!navigator.onLine")
    shelf()
    select("ds")
    shelf()
    select("lucy")
    assert page.evaluate("ember.cfg.tape === 'deep'")
    lighter()
    shelf()
    select("village")
    assert page.evaluate("ember.stage === 0 && ember.crate.film.root.visible")
    page.context.set_offline(False)
    assert not errors, errors


if __name__ == "__main__":
    handler = partial(Handler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for engine in ["webkit", "chromium"]:
                print("开始测试", engine, flush=True)
                args = ["--enable-unsafe-swiftshader"] if engine == "chromium" else []
                browser = getattr(pw, engine).launch(executable_path=os.getenv(engine.upper() + "_PATH"), args=args)
                try:
                    check(browser, "http://127.0.0.1:%d/" % server.server_port)
                    print(engine, "各款封面、阴影、打火机、切换、离线回退与刷新恢复通过", flush=True)
                finally:
                    browser.close()
        finally:
            server.shutdown()
