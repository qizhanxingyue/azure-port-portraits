#!/usr/bin/env python3
"""
将 raw_images/ 下的龙娘原图自动识别（按编号/姓名/龙种名/B站外号），
按 3:4（600x800，偏上构图保护面部）压缩转换为高清 WebP 输出到 portraits/<编号>.webp。
"""
import json
import pathlib
import sys
from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_images"
OUT_DIR = ROOT / "portraits"
MAP_FILE = ROOT / "tools" / "dragon-map.json"
ALLOWED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
TARGET_W, TARGET_H = 600, 800
WEBP_QUALITY = 85


def smart_fit_portrait(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "transparency" in img.info else "RGB")
    w, h = img.size
    target_ratio = target_w / target_h
    cur_ratio = w / h

    if cur_ratio > target_ratio:
        # 偏宽：裁左右，居中
        new_w = int(round(h * target_ratio))
        left = (w - new_w) // 2
        img = img.crop((left, 0, left + new_w, h))
    elif cur_ratio < target_ratio:
        # 偏高：裁上下，取上部 20% 锚点（优先保头肩）
        new_h = int(round(w / target_ratio))
        top = int(round((h - new_h) * 0.2))
        img = img.crop((0, top, w, top + new_h))

    if img.size[0] > target_w or img.size[1] > target_h:
        img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return img


def resolve_code(stem: str, alias_map: dict[str, str]) -> str | None:
    s = stem.strip().lower()
    if s in alias_map:
        return alias_map[s]
    # 支持 "RY-01｜烬棘" 或 "RY-01_烬棘" 或 "灭尽龙_1" 这类带分隔符命名
    for sep in ("｜", "|", "_", "-", " "):
        if sep in s:
            for part in s.split(sep):
                part = part.strip()
                if part in alias_map:
                    return alias_map[part]
    return None


def main() -> int:
    alias_map = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in RAW_DIR.iterdir() if p.is_file() and p.suffix.lower() in ALLOWED_EXTS)
    if not files:
        print(f"raw_images/ 目录为空：{RAW_DIR}")
        return 0

    converted = []
    unmatched = []
    for p in files:
        code = resolve_code(p.stem, alias_map)
        if not code:
            unmatched.append(p.name)
            continue
        out_path = OUT_DIR / f"{code}.webp"
        with Image.open(p) as im:
            fitted = smart_fit_portrait(im, TARGET_W, TARGET_H)
            fitted.save(out_path, format="WEBP", quality=WEBP_QUALITY, method=6)
        kb = out_path.stat().st_size / 1024
        converted.append((p.name, out_path.name, f"{kb:.1f} KB"))

    print(f"转换完成：{len(converted)} 张成功，{len(unmatched)} 张未识别")
    for src, dst, size in converted:
        print(f"  [OK] {src} -> portraits/{dst} ({size})")
        print(f"       https://testingcf.jsdelivr.net/gh/qizhanxingyue/azure-port-portraits@main/portraits/{dst}")
    for name in unmatched:
        print(f"  [SKIP] 未匹配到龙娘编号：{name}（请用编号/姓名/龙种名命名）")
    return 0 if not unmatched else 2


if __name__ == "__main__":
    sys.exit(main())
