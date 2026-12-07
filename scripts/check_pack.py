#!/usr/bin/env python3
"""检查导出的表情包 zip 是否符合微信/抖音规范。

用法:
  python3 check_pack.py --zip /tmp/wechat-sticker-pack-16.zip
  python3 check_pack.py --zip pack.zip --platform douyin
"""
import argparse
import io
import json
import re
import sys
import zipfile

from PIL import Image

RULES = {
    "wechat": {
        "root": "微信",
        "sticker": {"size": 240, "max_kb": 500, "count": (8, 24)},
        "cover": {"size": 240, "max_kb": 500, "transparent": True},
        "banner": {"size": (750, 400), "max_kb": 500},
        "icon": {"size": 50, "max_kb": 100, "transparent": True},
    },
    "douyin": {
        "root": "抖音",
        "sticker": {"size": None, "range": (240, 1000), "max_kb": 5000, "count": (1, 999)},
        "cover": {"size": None, "range": (240, 1000), "max_kb": 10240, "transparent": True},
    },
}


def alpha_ratio(im):
    if im.mode not in ("RGBA", "LA"):
        return 0.0
    a = im.getchannel("A")
    hist = a.histogram()
    return sum(hist[:16]) / max(1, sum(hist))


def check_image(im, size=None, rng=None, square=True):
    issues = []
    w, h = im.size
    if square and w != h:
        issues.append(f"不是正方形：{w}x{h}")
    if isinstance(size, tuple):
        if (w, h) != size:
            issues.append(f"尺寸应为 {size[0]}x{size[1]}，实际 {w}x{h}")
    elif size and (w != size or h != size):
        issues.append(f"尺寸应为 {size}x{size}，实际 {w}x{h}")
    if rng and not (rng[0] <= w <= rng[1]):
        issues.append(f"尺寸 {w} 不在 {rng[0]}～{rng[1]}")
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--platform", choices=["auto", "wechat", "douyin"], default="auto")
    a = ap.parse_args()

    report = {"zip": a.zip, "platforms": {}, "ok": True}
    with zipfile.ZipFile(a.zip) as z:
        names = z.namelist()
        keys = [a.platform] if a.platform != "auto" else list(RULES)
        for key in keys:
            rule = RULES[key]
            root = rule["root"] + "/"
            if not any(n.startswith(root) for n in names):
                continue
            p = {"stickers": 0, "issues": [], "warnings": []}
            stickers = [n for n in names if re.match(rf"^{re.escape(root)}\d{{2}}\.(png|gif)$", n)]
            p["stickers"] = len(stickers)
            lo, hi = rule["sticker"]["count"]
            if not (lo <= len(stickers) <= hi):
                p["issues"].append(f"表情数量 {len(stickers)}，要求 {lo}～{hi}")
            for n in stickers:
                im = Image.open(io.BytesIO(z.read(n)))
                kb = len(z.read(n)) / 1024
                issues = check_image(im, rule["sticker"].get("size"), rule["sticker"].get("range"))
                if kb > rule["sticker"]["max_kb"]:
                    issues.append(f"{kb:.0f}KB 超过 {rule['sticker']['max_kb']}KB")
                p["issues"].extend(f"{n}: {x}" for x in issues)
            for asset, spec in rule.items():
                if asset in ("root", "sticker"):
                    continue
                path = root + asset + ".png"
                if path not in names:
                    p["issues"].append(f"缺少 {asset}.png")
                    continue
                im = Image.open(io.BytesIO(z.read(path)))
                issues = check_image(im, spec.get("size"), spec.get("range"), square=asset != "banner")
                kb = len(z.read(path)) / 1024
                if kb > spec["max_kb"]:
                    issues.append(f"{kb:.0f}KB 超过 {spec['max_kb']}KB")
                if spec.get("transparent"):
                    r = alpha_ratio(im)
                    if r < 0.02:
                        issues.append(f"透明像素只有 {r:.0%}，可能不是透明底")
                    elif r > 0.9:
                        p["warnings"].append(f"{asset}.png 透明像素 {r:.0%}，可能抠掉了主体")
                p["issues"].extend(f"{path}: {x}" for x in issues)
            if root + "投稿信息.md" not in names:
                p["issues"].append("缺少 投稿信息.md")
            report["platforms"][key] = p
            if p["issues"]:
                report["ok"] = False
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
