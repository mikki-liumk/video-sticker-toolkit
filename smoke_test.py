#!/usr/bin/env python3
"""视频抽帧表情包工具的端到端冒烟测试。

用法:
  python3 smoke_test.py --url http://127.0.0.1:3000/ --video /tmp/photos.webm --out /tmp/pack.zip

依赖: playwright, Pillow。选择器按中文界面写，换项目时改这里即可。
"""
import argparse
import io
import json
import re
import sys
import zipfile

from PIL import Image
from playwright.sync_api import sync_playwright

CHROMIUM = "/usr/bin/chromium"


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:3000/")
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", default="/tmp/sticker-pack.zip")
    ap.add_argument("--target", type=int, default=16)
    ap.add_argument("--timeout", type=int, default=120000)
    return ap.parse_args()


def main():
    a = parse_args()
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROMIUM)
        pg = b.new_page(viewport={"width": 1600, "height": 1000}, accept_downloads=True)
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.goto(a.url)
        pg.evaluate("localStorage.clear()")
        pg.set_input_files("input[type=file]", a.video)
        pg.get_by_role("button", name="开始抽帧").click()
        pg.wait_for_selector(".tab", timeout=a.timeout)
        pg.wait_for_timeout(800)

        # 画面不够多时，工具会提示并可手动凑满
        fill = pg.get_by_role("button", name=f"仍要凑满 {a.target} 张")
        if fill.count():
            fill.click()
            pg.wait_for_timeout(300)
        adopt = pg.get_by_role("button", name="采纳全部推荐")
        if adopt.count():
            adopt.click()
            pg.wait_for_timeout(300)

        btn = pg.locator("button", has_text="张素材包").first
        btn.scroll_into_view_if_needed()
        btn.click(force=True)
        pg.wait_for_function(
            "()=>{const a=[...document.querySelectorAll('a')].find(a=>a.textContent.includes('下载')&&a.href!=='#');return !!a}",
            timeout=a.timeout,
        )
        with pg.expect_download() as d:
            pg.locator("a", has_text="下载").first.click()
        d.value.save_as(a.out)
        b.close()

    # 校验 zip：目录、数量、尺寸
    result = {"zip": a.out, "platforms": {}, "console_errors": errors}
    with zipfile.ZipFile(a.out) as z:
        names = z.namelist()
        roots = sorted({n.split("/")[0] for n in names if "/" in n})
        result["roots"] = roots
        for root in roots:
            stickers = [n for n in names if re.match(rf"^{re.escape(root)}/\d{{2}}\.png$", n)]
            sizes = []
            for n in stickers:
                im = Image.open(io.BytesIO(z.read(n)))
                sizes.append(im.size)
            result["platforms"][root] = {
                "stickers": len(stickers),
                "sizes": sorted({f"{w}x{h}" for w, h in sizes}),
            }
    result["ok"] = bool(result["platforms"]) and not errors
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
