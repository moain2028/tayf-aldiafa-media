#!/usr/bin/env python3
"""
tayf_images.py — أداة معالجة صور موقع «طيف الضيافة» (tayfaldiafa.com)

أوامر:
  scan     <مجلد>                 بصمة SHA-256 + كشف المكرر بالبايت والمتقارب بصريًا لكل المجلد
  process  <manifest.csv>         معالجة الصور حسب الـ manifest (ماستر + نسخ ويب + تقرير)
  video    <ملف> [خيارات]          قص مقطع، حذف الصوت، MP4 H.264 + WebM VP9 + صورة غلاف

المبادئ (من وثائق العميل):
  - لا تكبير أبدًا، ولا ذكاء اصطناعي، ولا تعديل لمحتوى الصورة: قص + تصغير + ضغط فقط.
  - الماستر: JPEG عالي الجودة بنسبة الخانة بالضبط، بلا ختم، مع بيانات الملكية (IPTC + XMP).
  - نسخ الويب: AVIF + WebP + JPEG بعروض 480/768/1080/1280 مع ختم خفيف وبيانات الملكية.
  - حذف كل EXIF وGPS وبيانات الجوال، وتصحيح الاتجاه قبل الحذف، وتحويل اللون إلى sRGB.

المتطلبات: Python 3.10+، Pillow ≥ 11.3 (فيه AVIF)، ImageHash، exiftool، ffmpeg (للفيديو).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageCms, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat, features

try:
    import imagehash
except ImportError:  # الكشف المتقارب اختياري
    imagehash = None

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- الخانات
# المقاس المستهدف لكل خانة (عرض×ارتفاع). النسبة تُحترم بالضبط، والمقاس سقف لا يُتجاوز بالتكبير.
SLOTS: dict[str, tuple[int, int]] = {
    "bg":       (1152, 2048),   # خلفيات 9:16
    "card":     (1000, 1325),   # بطاقات
    "product":  (1000, 753),    # منتجات
    "section":  (1360, 1712),   # أقسام
    "event":    (1800, 1200),   # مناسبات 3:2
    "fashion":  (624, 1248),    # أزياء 1:2
    "menu":     (1000, 1000),   # منيو 1:1
    "og":       (1200, 630),    # Open Graph
    # نسب عامة للاستخدامات الأخرى (السقف = أطول ضلع 2048)
    "r9x16":    (1152, 2048),
    "r16x9":    (2048, 1152),
    "r21x9":    (2048, 878),
    "r3x4":     (1536, 2048),
    "r4x5":     (1638, 2048),
    "r1x1":     (2048, 2048),
    "orig":     (0, 0),         # بنسبة الصورة المُحضَّرة كما هي (معرض) — بلا قص، السقف 2048 لأطول ضلع
}

# فئة الحجم المستهدف لكل خانة (بالكيلوبايت) — تنطبق على كل العروض ≥ 768، و480 = مصغّرة
TIER = {
    "bg": "hero", "section": "hero", "event": "hero", "og": "hero",
    "r9x16": "hero", "r16x9": "hero", "r21x9": "hero", "r4x5": "hero",
    "card": "card", "product": "card", "fashion": "card", "menu": "card",
    "r3x4": "card", "r1x1": "card", "orig": "hero",
}
BUDGET_KB = {"hero": 200, "card": 80, "thumb": 30}
# 2026-12-03: JPEG احتياطي فقط (AVIF/WebP هما الأساس)، فحدّه في فئة البطاقة 130KB حتى لا تنزل جودته تحت المقبول
BUDGET_FMT_KB = {("card", "jpg"): 130, ("thumb", "jpg"): 45}

WEB_WIDTHS = [480, 768, 1080, 1280]
FORMATS = ["avif", "webp", "jpg"]
# مدى الجودة الذي يبحث فيه الضاغط (الأعلى أولًا)
Q_RANGE = {"avif": (32, 72), "webp": (45, 88), "jpg": (50, 90)}
# حد أدنى للجودة: تحته تظهر تشوهات واضحة، فالأداة تتوقف عنده وتعلّم الملف NO بدل ما تخرّب الصورة
META_RESERVE = 6 * 1024  # مساحة بيانات الملكية (IPTC/XMP/ICC) التي تُضاف بعد الضغط
MASTER_Q = 92

SRGB_PROFILE = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
SRGB_ICC = SRGB_PROFILE.tobytes()


# ---------------------------------------------------------------- إعدادات الملكية
def load_config(path: Path | None) -> dict:
    cfg = {
        "owner": "طيف الضيافة",
        "owner_en": "Tayf Al-Diafa",
        "copyright": "© 2026 طيف الضيافة — جميع الحقوق محفوظة. tayfaldiafa.com",
        "website": "https://tayfaldiafa.com",
        "city": "الدمام",
        "province": "المنطقة الشرقية",
        "country": "المملكة العربية السعودية",
        "country_code": "SA",
        "watermark_text": "tayfaldiafa.com",
        "watermark_logo": str(HERE / "assets" / "logo.png"),
        "watermark_opacity": 0.30,
        "watermark_og": True,
        # 2026-12-03: الختم مُطفأ افتراضياً بطلب المالك. للتشغيل: "watermark_enabled": true في owner.json أو --watermark
        "watermark_enabled": False,
    }
    if path and path.exists():
        cfg.update(json.loads(path.read_text(encoding="utf-8")))
    return cfg


# ---------------------------------------------------------------- أدوات عامة
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_clean(path: Path) -> Image.Image:
    """يفتح الصورة، يصحح الاتجاه من EXIF، يحوّل إلى sRGB، ويرجع صورة RGB بلا أي بيانات."""
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    icc = im.info.get("icc_profile")
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    if icc:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            desc = ImageCms.getProfileDescription(src).strip().lower()
            if "srgb" not in desc:
                im = ImageCms.profileToProfile(im, src, SRGB_PROFILE, outputMode="RGB",
                                               renderingIntent=ImageCms.Intent.PERCEPTUAL)
        except Exception:
            pass
    if im.mode == "CMYK":
        im = im.convert("RGB")
    im = im.convert("RGB")
    clean = Image.new("RGB", im.size)
    clean.paste(im)  # نسخة جديدة بلا info/exif
    return clean


def crop_box(w: int, h: int, rw: int, rh: int, fx: float, fy: float) -> tuple[int, int, int, int]:
    """أكبر نافذة بنسبة rw:rh داخل الصورة، متمركزة على نقطة التركيز (fx, fy) من 0 إلى 1."""
    target = rw / rh
    if w / h > target:      # الصورة أعرض: نقص من الجانبين
        ch = h
        cw = round(h * target)
    else:                   # الصورة أطول: نقص من الأعلى والأسفل
        cw = w
        ch = round(w / target)
    cx = min(max(fx * w - cw / 2, 0), w - cw)
    cy = min(max(fy * h - ch / 2, 0), h - ch)
    return int(round(cx)), int(round(cy)), int(round(cx)) + cw, int(round(cy)) + ch


def auto_focus(im: Image.Image, rw: int, rh: int) -> tuple[float, float]:
    """نقطة تركيز تلقائية بسيطة: النافذة الأغنى بالتفاصيل (الحواف) على المحور الذي يُقص."""
    small = im.copy()
    small.thumbnail((256, 256))
    edges = small.convert("L").filter(ImageFilter.FIND_EDGES)
    w, h = edges.size
    x0, y0, x1, y1 = crop_box(w, h, rw, rh, 0.5, 0.5)
    cw, ch = x1 - x0, y1 - y0
    best, best_xy = -1.0, (0.5, 0.5)
    if cw < w:
        for x in range(0, w - cw + 1, max(1, (w - cw) // 24 or 1)):
            s = ImageStat.Stat(edges.crop((x, 0, x + cw, h))).mean[0]
            if s > best:
                best, best_xy = s, ((x + cw / 2) / w, 0.5)
    elif ch < h:
        for y in range(0, h - ch + 1, max(1, (h - ch) // 24 or 1)):
            s = ImageStat.Stat(edges.crop((0, y, w, y + ch))).mean[0]
            if s > best:
                best, best_xy = s, (0.5, (y + ch / 2) / h)
    return best_xy


def parse_focus(val: str, im: Image.Image, rw: int, rh: int) -> tuple[float, float, str]:
    val = (val or "").strip().lower()
    named = {"center": (0.5, 0.5), "top": (0.5, 0.0), "bottom": (0.5, 1.0),
             "left": (0.0, 0.5), "right": (1.0, 0.5)}
    if val in ("", "center"):
        return 0.5, 0.5, "center"
    if val in named:
        return (*named[val], val)
    if val == "auto":
        fx, fy = auto_focus(im, rw, rh)
        return fx, fy, f"auto({fx:.2f},{fy:.2f})"
    fx, fy = (float(v) for v in val.split(","))
    return fx, fy, f"{fx:.2f},{fy:.2f}"


def fit_no_upscale(cw: int, ch: int, tw: int, th: int) -> tuple[int, int]:
    """يصغّر إلى مقاس الخانة إن كانت القصة أكبر منه، وإلا يبقيها كما هي (لا تكبير)."""
    if cw >= tw and ch >= th:
        return tw, th
    return cw, ch


# ---------------------------------------------------------------- الختم المائي
_font_cache: dict = {}


def _font(size: int) -> ImageFont.FreeTypeFont:
    if size not in _font_cache:
        # النطاق لاتيني: خط لاتيني (خط النسخ العربي ما فيه حروف لاتينية)
        for p in ("/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if os.path.exists(p):
                _font_cache[size] = ImageFont.truetype(p, size)
                break
        else:
            _font_cache[size] = ImageFont.load_default()
    return _font_cache[size]


def watermark(im: Image.Image, cfg: dict) -> Image.Image:
    """ختم خفيف في الزاوية السفلية: الشعار + النطاق، بشفافية منخفضة وظل ناعم ليُقرأ على أي خلفية."""
    w, h = im.size
    base = im.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    short = min(w, h)
    pad = max(10, round(short * 0.03))
    op = float(cfg["watermark_opacity"])

    logo = None
    lp = cfg.get("watermark_logo")
    if lp and os.path.exists(lp):
        logo = Image.open(lp).convert("RGBA")
        lh = max(28, round(short * 0.11))
        logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)

    text = cfg["watermark_text"]
    fs = max(11, round(short * 0.028))
    font = _font(fs)
    d = ImageDraw.Draw(layer)
    tb = d.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    block_w = max(tw, logo.width if logo else 0)
    x_right = w - pad
    y = h - pad - th
    tx = x_right - block_w + (block_w - tw) // 2
    # ظل خفيف ثم النص
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((tx + 1, y - tb[1] + 1), text, font=font, fill=(0, 0, 0, round(255 * op * 0.9)))
    d.text((tx, y - tb[1]), text, font=font, fill=(255, 255, 255, round(255 * op * 1.6)))
    if logo:
        a = logo.split()[-1].point(lambda v: round(v * op * 1.6))
        logo.putalpha(a)
        lx = x_right - block_w + (block_w - logo.width) // 2
        ly = y - logo.height - round(fs * 0.3)
        sh = Image.new("RGBA", logo.size, (0, 0, 0, 0))
        sh.putalpha(logo.split()[-1].point(lambda v: round(v * 0.5)))
        shadow.alpha_composite(sh, (lx + 1, ly + 1))
        layer.alpha_composite(logo, (lx, ly))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, fs // 10)))
    out = Image.alpha_composite(base, shadow)
    out = Image.alpha_composite(out, layer)
    return out.convert("RGB")


# ---------------------------------------------------------------- الترميز والضغط
def encode(im: Image.Image, fmt: str, q: int, master: bool = False) -> bytes:
    b = io.BytesIO()
    if fmt == "jpg":
        im.save(b, "JPEG", quality=q, optimize=True, progressive=True,
                subsampling=0 if master else 2, icc_profile=SRGB_ICC)
    elif fmt == "webp":
        im.save(b, "WEBP", quality=q, method=6, icc_profile=SRGB_ICC)
    elif fmt == "avif":
        im.save(b, "AVIF", quality=q, speed=6, subsampling="4:2:0", icc_profile=SRGB_ICC)
    return b.getvalue()


def encode_to_budget(im: Image.Image, fmt: str, budget: int) -> tuple[bytes, int, bool]:
    """بحث ثنائي عن أعلى جودة تحت الحجم المستهدف. يرجع (البايتات، الجودة، هل التزم بالحجم)."""
    lo, hi = Q_RANGE[fmt]
    data = encode(im, fmt, hi)
    if len(data) <= budget:
        return data, hi, True
    best = None
    while lo <= hi:
        mid = (lo + hi) // 2
        d = encode(im, fmt, mid)
        if len(d) <= budget:
            best = (d, mid)
            lo = mid + 1
        else:
            hi = mid - 1
    if best:
        return best[0], best[1], True
    qmin = Q_RANGE[fmt][0]
    return encode(im, fmt, qmin), qmin, False


# ---------------------------------------------------------------- بيانات الملكية
def write_metadata(paths: list[Path], cfg: dict, title: str = "", desc: str = "") -> None:
    """يمسح أي بيانات متبقية ثم يكتب IPTC (للـ JPEG) وXMP (لكل الصيغ). لا GPS ولا بيانات جهاز."""
    if not paths:
        return
    common = [
        "-overwrite_original", "-m", "-charset", "iptc=UTF8",
        "-all=", "-tagsfromfile", "@", "-icc_profile",  # يحذف كل شي ويُبقي ملف sRGB فقط
        f"-XMP-dc:Creator={cfg['owner']}",
        f"-XMP-dc:Rights={cfg['copyright']}",
        f"-XMP-photoshop:Credit={cfg['owner']}",
        f"-XMP-photoshop:City={cfg['city']}",
        f"-XMP-photoshop:State={cfg['province']}",
        f"-XMP-photoshop:Country={cfg['country']}",
        f"-XMP-iptcCore:CountryCode={cfg['country_code']}",
        f"-XMP-iptcCore:CreatorWorkURL={cfg['website']}",
        f"-XMP-xmpRights:WebStatement={cfg['website']}",
        "-XMP-xmpRights:Marked=True",
        f"-XMP-plus:CopyrightOwnerName={cfg['owner']}",
        f"-XMP-plus:LicensorURL={cfg['website']}",
    ]
    if title:
        common.append(f"-XMP-dc:Title={title}")
    if desc:
        common.append(f"-XMP-dc:Description={desc}")
    jpgs = [str(p) for p in paths if p.suffix == ".jpg"]
    others = [str(p) for p in paths if p.suffix != ".jpg"]
    iptc = [
        "-IPTC:CodedCharacterSet=UTF8",
        f"-IPTC:By-line={cfg['owner']}",
        f"-IPTC:CopyrightNotice={cfg['copyright']}",
        f"-IPTC:Credit={cfg['owner']}",
        f"-IPTC:Source={cfg['website']}",
        f"-IPTC:City={cfg['city']}",
        f"-IPTC:Province-State={cfg['province']}",
        f"-IPTC:Country-PrimaryLocationName={cfg['country']}",
        f"-IPTC:Country-PrimaryLocationCode={cfg['country_code']}",
        f"-EXIF:Artist={cfg['owner_en']}",
        f"-EXIF:Copyright={cfg['copyright']}",
    ]
    if title:
        iptc.append(f"-IPTC:ObjectName={title}")
    if desc:
        iptc.append(f"-IPTC:Caption-Abstract={desc}")
    if jpgs:
        subprocess.run(["exiftool", *common, *iptc, *jpgs], check=True, capture_output=True)
    if others:
        subprocess.run(["exiftool", *common, *others], check=True, capture_output=True)


# ---------------------------------------------------------------- scan
def phash_of(path: Path):
    if imagehash is None:
        return None
    try:
        return imagehash.phash(ImageOps.exif_transpose(Image.open(path)))
    except Exception:
        return None


def cmd_scan(args) -> None:
    folder = Path(args.folder)
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".heic"))
    rows, by_sha, hashes = [], {}, []
    for p in files:
        s = sha256(p)
        ph = phash_of(p)
        with Image.open(p) as im:
            w, h = ImageOps.exif_transpose(im).size
        rows.append({"file": str(p.relative_to(folder)), "bytes": p.stat().st_size, "width": w,
                     "height": h, "sha256": s, "phash": str(ph) if ph is not None else "",
                     "exact_dup_of": "", "near_dup_of": "", "near_distance": ""})
        by_sha.setdefault(s, []).append(len(rows) - 1)
        hashes.append(ph)
    for idxs in by_sha.values():
        for i in idxs[1:]:
            rows[i]["exact_dup_of"] = rows[idxs[0]]["file"]
    if imagehash is not None:
        for i in range(len(rows)):
            if rows[i]["exact_dup_of"] or hashes[i] is None:
                continue
            for j in range(i):
                if hashes[j] is None or rows[j]["exact_dup_of"]:
                    continue
                d = hashes[i] - hashes[j]
                if d <= args.threshold:
                    rows[i]["near_dup_of"] = rows[j]["file"]
                    rows[i]["near_distance"] = d
                    break
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    ex = sum(1 for r in rows if r["exact_dup_of"])
    nd = sum(1 for r in rows if r["near_dup_of"])
    print(f"scan: {len(rows)} files | exact duplicates: {ex} | near duplicates (pHash ≤ {args.threshold}): {nd} -> {out}")


# ---------------------------------------------------------------- process
@dataclass
class Item:
    src: str
    name: str
    category: str
    slot: str
    focus: str = "center"
    title: str = ""
    alt: str = ""
    extra_width: str = ""  # عرض إضافي موحّد لمجموعة العرض (كل صور الصف تتوفر بهذا العرض نفسه)
    prepared: str = ""   # اختياري: ملف مُحضَّر (بعد prepare.py) تؤخذ منه البكسلات؛ الأصل يبقى src للبصمة والأرشفة


def read_manifest(path: Path) -> list[Item]:
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        fields = set(Item.__dataclass_fields__)
        return [Item(**{k: v for k, v in d.items() if k in fields}) for d in data]
    with open(path, encoding="utf-8-sig") as f:
        fields = set(Item.__dataclass_fields__)
        return [Item(**{k: (v or "").strip() for k, v in r.items() if k in fields}) for r in csv.DictReader(f)]


def cmd_process(args) -> None:
    if not features.check("avif"):
        sys.exit("Pillow بدون AVIF — ثبّت Pillow ≥ 11.3")
    if not shutil.which("exiftool"):
        sys.exit("exiftool غير مثبت")
    cfg = load_config(Path(args.config) if args.config else None)
    if getattr(args, "watermark", False):
        cfg["watermark_enabled"] = True
    manifest = Path(args.manifest)
    src_root = Path(args.src) if args.src else manifest.parent
    out = Path(args.out)
    items = read_manifest(manifest)
    report = []
    seen_sha, seen_ph = {}, []

    for it in items:
        if it.slot not in SLOTS:
            sys.exit(f"{it.name}: خانة غير معروفة «{it.slot}». المتاح: {', '.join(SLOTS)}")
        sp = src_root / it.src
        s = sha256(sp)
        src_bytes = sp.stat().st_size
        notes = []
        if s in seen_sha and seen_sha[s][1] != it.src:
            notes.append(f"exact duplicate of {seen_sha[s][0]}")
        ph = phash_of(sp)
        if ph is not None:
            for other, osrc, oph in seen_ph:
                if osrc != it.src and ph - oph <= args.threshold:
                    notes.append(f"near duplicate of {other} (pHash d={ph - oph})")
                    break
            seen_ph.append((it.name, it.src, ph))
        seen_sha.setdefault(s, (it.name, it.src))

        # 1) الأصل كما هو + بصمته
        od = out / "originals"
        if not args.no_originals:
            od.mkdir(parents=True, exist_ok=True)
        orig_path = od / f"{it.name}{sp.suffix.lower()}"
        if not args.no_originals:
            shutil.copy2(sp, orig_path)

        # 2) تنظيف: اتجاه + sRGB + بلا بيانات
        im = load_clean(Path(args.prepared) / it.prepared) if (it.prepared and args.prepared) else load_clean(sp)
        W, H = im.size
        tw, th = SLOTS[it.slot]
        if it.slot == "orig":
            sc = min(1.0, 2048 / max(W, H))
            tw, th = round(W * sc), round(H * sc)
        fx, fy, flabel = parse_focus(it.focus, im, tw, th)
        box = crop_box(W, H, tw, th, fx, fy)
        crop = im.crop(box)
        mw, mh = fit_no_upscale(crop.width, crop.height, tw, th)
        master = crop.resize((mw, mh), Image.LANCZOS) if (mw, mh) != crop.size else crop
        coverage = min(mw / tw, 1.0)
        if mw < tw:
            notes.append(f"source too small for slot: master {mw}x{mh} = {coverage:.0%} of {tw}x{th} (no upscaling)")

        base = dict(name=it.name, src=it.src, src_sha256=s, src_bytes=src_bytes,
                    src_w=W, src_h=H, category=it.category, slot=it.slot,
                    slot_target=f"{tw}x{th}", focus=flabel, crop=f"{box[0]},{box[1]},{box[2]},{box[3]}")
        report.append({**base, "variant": "original", "format": sp.suffix.lower().lstrip("."),
                       "width": W, "height": H, "bytes": src_bytes, "quality": "", "budget_kb": "",
                       "within_budget": "", "watermark": "no", "file": str(orig_path.relative_to(out)),
                       "notes": "; ".join(notes)})

        # 3) الماستر: JPEG عالي الجودة بلا ختم
        md = out / "masters" / it.category
        md.mkdir(parents=True, exist_ok=True)
        mp = md / f"{it.name}.jpg"
        mp.write_bytes(encode(master, "jpg", MASTER_Q, master=True))
        write_metadata([mp], cfg, it.title, it.alt)
        report.append({**base, "variant": "master", "format": "jpg", "width": mw, "height": mh,
                       "bytes": mp.stat().st_size, "quality": MASTER_Q, "budget_kb": "",
                       "within_budget": "", "watermark": "no", "file": str(mp.relative_to(out)),
                       "notes": ""})

        # 4) نسخ الويب (أو OG)
        wd = out / "web" / it.category
        wd.mkdir(parents=True, exist_ok=True)
        written = []
        if it.slot == "og":
            variants = [(mw, master)]
            fmts = ["jpg", "webp"]   # منصات التواصل تقرأ JPEG؛ WebP احتياط
        else:
            widths = [w for w in WEB_WIDTHS if w <= mw] or [mw]
            if mw not in widths and mw < WEB_WIDTHS[-1] and mw > widths[-1]:
                widths.append(mw)  # أكبر عرض متاح فعلًا من الأصل
            if it.extra_width and int(it.extra_width) <= mw and int(it.extra_width) not in widths:
                widths = sorted(widths + [int(it.extra_width)])
            variants = [(w, master.resize((w, round(w * mh / mw)), Image.LANCZOS) if w != mw else master)
                        for w in widths]
            fmts = FORMATS
        do_wm = bool(cfg.get("watermark_enabled", False)) and (it.slot != "og" or cfg.get("watermark_og", True))
        for w, vim in variants:
            vim_wm = watermark(vim, cfg) if do_wm else vim
            tier = "thumb" if w <= 480 else TIER[it.slot]
            for fmt in fmts:
                bkb = BUDGET_FMT_KB.get((tier, fmt), BUDGET_KB[tier])
                budget = bkb * 1024
                data, q, ok = encode_to_budget(vim_wm, fmt, budget - META_RESERVE)
                p = wd / f"{it.name}-{w}.{fmt}"
                p.write_bytes(data)
                written.append(p)
                report.append({**base, "variant": f"web-{w}", "format": fmt, "width": vim_wm.width,
                               "height": vim_wm.height, "bytes": len(data), "quality": q,
                               "budget_kb": bkb, "within_budget": "yes" if ok else "NO",
                               "watermark": "yes" if do_wm else "no", "file": str(p.relative_to(out)),
                               "notes": ""})
        write_metadata(written, cfg, it.title, it.alt)
        # الأحجام بعد كتابة البيانات
        for r in report:
            if r["name"] == it.name and r["variant"].startswith("web"):
                r["bytes"] = (out / r["file"]).stat().st_size
                r["within_budget"] = "yes" if r["bytes"] <= r["budget_kb"] * 1024 else "NO"
        print(f"✓ {it.name}: {W}x{H} -> master {mw}x{mh} ({it.slot}) + {len(written)} web files"
              + (f"  [{'; '.join(notes)}]" if notes else ""))

    rp = out / "report.csv"
    with open(rp, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=list(report[0].keys()))
        wr.writeheader()
        wr.writerows(report)
    print(f"report -> {rp}")


# ---------------------------------------------------------------- video
def cmd_video(args) -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg غير مثبت")
    src = Path(args.input)
    out = Path(args.out) / "video" / args.category
    out.mkdir(parents=True, exist_ok=True)
    name = args.name or src.stem
    trim = []
    if args.start:
        trim += ["-ss", str(args.start)]
    if args.duration:
        trim += ["-t", str(args.duration)]
    vf = f"scale='min({args.width},iw)':-2:flags=lanczos,fps={args.fps},format=yuv420p"
    meta = ["-map_metadata", "-1", "-metadata", f"copyright={args.copyright}", "-metadata", f"artist={args.owner}"]
    mp4 = out / f"{name}.mp4"
    webm = out / f"{name}.webm"
    poster = out / f"{name}-poster.jpg"
    run = lambda c: subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *c], check=True)
    run([*trim, "-i", str(src), "-an", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf),
         "-profile:v", "high", "-movflags", "+faststart", *meta, str(mp4)])
    run([*trim, "-i", str(src), "-an", "-vf", vf, "-c:v", "libvpx-vp9", "-crf", str(args.crf + 10), "-b:v", "0",
         "-row-mt", "1", "-deadline", "good", "-cpu-used", "2", *meta, str(webm)])
    run(["-ss", str(args.poster_at), "-i", str(mp4), "-frames:v", "1", "-q:v", "3", str(poster)])
    for p in (src, mp4, webm, poster):
        print(f"{p.name:40s} {p.stat().st_size/1024:9.1f} KB")


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="أداة معالجة صور طيف الضيافة")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="بصمات + كشف المكرر لمجلد كامل")
    s.add_argument("folder")
    s.add_argument("--out", default="out/scan.csv")
    s.add_argument("--threshold", type=int, default=6, help="أقصى مسافة pHash للمتقارب (افتراضي 6)")
    s.set_defaults(func=cmd_scan)

    p = sub.add_parser("process", help="معالجة حسب manifest")
    p.add_argument("manifest")
    p.add_argument("--src", help="مجلد الصور الخام (افتراضي: مجلد الـ manifest)")
    p.add_argument("--out", default="out")
    p.add_argument("--config", help="ملف JSON لبيانات الملكية والختم")
    p.add_argument("--threshold", type=int, default=6)
    p.add_argument("--prepared", help="مجلد الصور المُحضَّرة (ناتج prepare.py)")
    p.add_argument("--watermark", action="store_true", help="تشغيل الختم المائي على نسخ الويب (مُطفأ افتراضياً)")
    p.add_argument("--no-originals", action="store_true", help="لا تنسخ الأصول (تُؤرشف بأسمائها الأصلية خارج الأداة)")
    p.set_defaults(func=cmd_process)

    v = sub.add_parser("video", help="معالجة فيديو")
    v.add_argument("input")
    v.add_argument("--name")
    v.add_argument("--category", default="video")
    v.add_argument("--out", default="out")
    v.add_argument("--start", type=float, default=0)
    v.add_argument("--duration", type=float)
    v.add_argument("--width", type=int, default=1280)
    v.add_argument("--fps", type=int, default=30)
    v.add_argument("--crf", type=int, default=23)
    v.add_argument("--poster-at", type=float, default=0.5)
    v.add_argument("--owner", default="Tayf Al-Diafa")
    v.add_argument("--copyright", default="(c) 2026 Tayf Al-Diafa - tayfaldiafa.com")
    v.set_defaults(func=cmd_video)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
