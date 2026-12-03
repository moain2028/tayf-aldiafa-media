#!/usr/bin/env python3
"""build_v4.py — المراجعة 4 (تصحيح المالك 2026-12-03): تحسين وعرض احترافي بلا إزالة أي شيء من المشهد الحقيقي.
لكل صورة: (1) مصدر البكسلات = الأصل، أو نسخة محسّنة الدقة بالذكاء الاصطناعي فقط إن كانت الصورة بلا أي شخص؛
(2) إزالة ما كُتب فوق الصورة فقط (رقم/اسم/ختم تاريخ/تعليق)؛ (3) قص لإزالة الفراغ الزائد وتوحيد شكل الصف دون قطع رأس أو شعار؛
(4) تحسين كلاسيكي (توازن أبيض، تعريض، تباين، تنظيف خفيف، حدّة) + توحيد السطوع والحرارة داخل كل مجموعة.
الناتج: prepared_v4/<id>.png + v4/layout.json
"""
import json, sys, os
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prepare import composite_ai
import classic_overlay as CO
from rot import rot_crop

SHAPES = {"P": (3, 4), "P45": (4, 5), "P23": (2, 3), "T": (9, 16), "S": (1, 1), "L": (4, 3), "L32": (3, 2), "W": (16, 9), "W2": (2, 1)}
MAXLONG = 2048

def text_mask_remove(img, boxes):
    """إزالة نص أبيض مضاف (ختم تاريخ) داخل صندوق صغير: قناع للبكسلات الأفتح من محيطها ثم ترميم — لا يُمسّ ما حوله."""
    h, w = img.shape[:2]
    for l, t, r, b in boxes:
        x0, y0, x1, y1 = int(l*w), int(t*h), int(r*w), int(b*h)
        roi = img[y0:y1, x0:x1]
        g = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY).astype(np.float32)
        bg = cv2.medianBlur(roi, 31 if min(roi.shape[:2]) > 31 else 15)
        d = g - cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY).astype(np.float32)
        m = (np.abs(d) > 14).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        full = np.zeros((h, w), np.uint8); full[y0:y1, x0:x1] = m
        img = cv2.inpaint(img, full, 4, cv2.INPAINT_TELEA)
    return img

def crop_window(w, h, shape, box):
    """أصغر نافذة بنسبة الشكل تحتوي صندوق الإبقاء؛ إن لم تسعها الصورة تُؤخذ أكبر نافذة بالنسبة متمركزة على الصندوق."""
    rw, rh = SHAPES[shape]; ar = rw / rh
    l, t, r, b = box[0]*w, box[1]*h, box[2]*w, box[3]*h
    bw, bh = r - l, b - t
    cw = max(bw, bh * ar); ch = cw / ar
    if cw > w: cw = w; ch = cw / ar
    if ch > h: ch = h; cw = ch * ar
    cx, cy = (l + r) / 2, (t + b) / 2
    x0 = min(max(cx - cw/2, 0), w - cw); y0 = min(max(cy - ch/2, 0), h - ch)
    return int(round(x0)), int(round(y0)), int(round(cw)), int(round(ch))

def enhance_classic(img):
    f = img.astype(np.float32)
    means = f.reshape(-1, 3).mean(0); gray = means.mean()
    f *= np.clip(1 + 0.35 * (gray / means - 1), 0.93, 1.07)
    lum = f @ np.array([0.114, 0.587, 0.299], np.float32)
    lo, hi = np.percentile(lum, [0.3, 99.7])
    if hi - lo > 40: f = 0.6 * (f - lo) * (255.0 / (hi - lo)) + 0.4 * f
    f = np.clip(f, 0, 255) / 255.0
    f = f + 0.10 * (f - 0.5) * (1 - np.abs(2 * f - 1))
    return np.clip(f * 255, 0, 255).astype(np.uint8)

def finish(img, ai_src):
    if not ai_src:   # مصدر تيليجرام: تنظيف تشويش الضغط بخفة + حدّة خفيفة
        img = cv2.fastNlMeansDenoisingColored(img, None, 2, 3, 5, 15)
        blur = cv2.GaussianBlur(img, (0, 0), 1.0); img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)
    return img

def _look(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32); lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    return float(hsv[..., 1].mean()) + 1e-3, float(lab[..., 0].std()) + 1e-3, float(lab[..., 0].mean())

def keep_natural(raw, enh):
    """حارس الواقعية: إن غيّر التحسين تشبّع الصورة أكثر من 10% أو رفع تباينها أكثر من 12% أو حرّك سطوعها أكثر من 12 درجة، يُخفَّف نحو الأصل حتى يدخل الحدود."""
    s0, c0, l0 = _look(raw)
    for a in (1.0, 0.75, 0.5, 0.25, 0.0):
        out = enh if a == 1.0 else cv2.addWeighted(enh, a, raw, 1 - a, 0)
        s, c, l = _look(out)
        if abs(s / s0 - 1) <= 0.10 and c / c0 <= 1.12 and abs(l - l0) <= 12: break
    return out, a

def stats(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    return float(np.median(lab[..., 0])), float(lab[..., 2].mean() - 128)   # سطوع وسيط، ميل أصفر/أزرق

def harmonise(img, L, B, tL, tB):
    """تقريب سطوع وحرارة الصورة من وسيط مجموعتها (نصف المسافة، بحدود) حتى لا تقفز صورة في الصف."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    dL = float(np.clip(0.5 * (tL - L), -18, 18)); dB = float(np.clip(0.5 * (tB - B), -6, 6))
    l = lab[..., 0] / 255.0
    g = np.log(max(0.02, min(0.98, (L + dL) / 255.0))) / np.log(max(0.02, min(0.98, L / 255.0)))
    lab[..., 0] = np.clip(np.power(np.clip(l, 1e-4, 1), g) * 255, 0, 255)
    lab[..., 2] = np.clip(lab[..., 2] + dB, 0, 255)
    return cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR), dL, dB

def main(run, src_dir, out_dir):
    sys.path.insert(0, run + "/v4"); import layout as LY
    u = json.load(open(run + "/uniq.json")); os.makedirs(out_dir, exist_ok=True)
    boxes = {}
    for line in open(run + "/v4/boxes.txt"):
        if line.startswith("#") or not line.strip(): continue
        p = line.split(); boxes[p[0]] = (p[1], [float(x) for x in p[2:6]], float(p[6]) if len(p) > 6 else 0.0)
    groups = json.load(open(run + "/v4/groups.json"))     # id -> group id
    items = {}
    for key, (shape, box, rot) in sorted(boxes.items()):
        i = int(key); fn = u[i]["file"].split("/")[-1]
        orig = cv2.imread(os.path.join(src_dir, fn)); oh, ow = orig.shape[:2]
        ai_src = i in LY.AI_ENH and os.path.exists(f"{run}/enh/h{key}.png")
        img = orig
        ov = LY.OVERLAY.get(i); ov_note = ""
        if ov:
            if ov["kind"] == "textmask": img = text_mask_remove(img, ov["boxes"]); ov_note = "textmask"
            elif ov["kind"] == "classic":
                for bx in ov["boxes"]: img = CO.fill(img, CO.tophat_mask(img, bx), "v")
                ov_note = "classic-fill"
            elif ov["kind"] == "strokes":
                m = CO.stroke_mask(img, ov["boxes"][0]); before = img.copy()
                img, m = CO.paste_under_mask(img, cv2.imread(f"{run}/ai/{ov['ai']}"), m, keep=ov.get("keep"))
                for bx in ov.get("classic", []): img = CO.fill(img, CO.tophat_mask(img, bx), "v")
                ov_note = "strokes-only %.1f%%" % (100*(cv2.absdiff(img, before).max(axis=2) > 0).mean())
            else:
                ai = cv2.imread(f"{run}/ai/{ov['ai']}")
                img, inl, good = composite_ai(img, ai, ov["boxes"], feather=0.004, diff_thr=ov.get("diff")); ov_note = f"ai-region {inl}/{good}"
        if ai_src:
            hi = cv2.imread(f"{run}/enh/h{key}.png")
            if ov:   # الكتابة المضافة أزيلت من الأصل؛ النسخة المحسّنة تحملها، فلا تُستخدم
                ai_src = False
            else:
                img = hi
        h, w = img.shape[:2]; rw, rh = SHAPES[shape]
        if rot:
            img, fits = rot_crop(img, rot, rw / rh, box); cw, ch = img.shape[1], img.shape[0]; x0 = y0 = -1
        else:
            x0, y0, cw, ch = crop_window(w, h, shape, box); img = img[y0:y0+ch, x0:x0+cw]
        n = min(cw // rw, ch // rh); nw, nh = n * rw, n * rh      # نسبة مضبوطة بالبكسل: كل صور الشكل الواحد تتطابق مقاساتها عند أي عرض مشترك
        ox, oy = (img.shape[1] - nw) // 2, (img.shape[0] - nh) // 2; img = img[oy:oy+nh, ox:ox+nw]; cw, ch = nw, nh
        if max(cw, ch) > MAXLONG:
            n = MAXLONG // max(rw, rh); img = cv2.resize(img, (n * rw, n * rh), interpolation=cv2.INTER_AREA)
        raw = img.copy()
        img = enhance_classic(img)
        items[key] = dict(img=img, raw=raw, rot=rot, ai_src=ai_src, shape=shape, src=fn, src_w=ow, src_h=oh, ov=ov_note,
                          crop_frac=[round(x0/w, 4), round(y0/h, 4), round((x0+cw)/w, 4), round((y0+ch)/h, 4)] if not rot else "rotated")
    # توحيد المجموعات
    by = {}
    for k in items: by.setdefault(groups[k], []).append(k)
    out = {}
    for g, ks in by.items():
        st = {k: stats(items[k]["img"]) for k in ks}
        tL = float(np.median([s[0] for s in st.values()])); tB = float(np.median([s[1] for s in st.values()]))
        for k in ks:
            it = items[k]; img, dL, dB = harmonise(it["img"], st[k][0], st[k][1], tL, tB)
            img, nat = keep_natural(it["raw"], img)
            img = finish(img, it["ai_src"])
            cv2.imwrite(f"{out_dir}/{k}.png", img)
            L2, B2 = stats(img)
            out[k] = dict(src=it["src"], src_w=it["src_w"], src_h=it["src_h"], shape=it["shape"], crop_frac=it["crop_frac"], ai_enhanced=bool(it["ai_src"]),
                          overlay=it["ov"], rotation_deg=it["rot"], enhance_strength=nat, group=g, out_w=img.shape[1], out_h=img.shape[0], L_before=round(st[k][0], 1), L_after=round(L2, 1),
                          group_L_target=round(tL, 1), warm_after=round(B2, 1))
    json.dump(out, open(run + "/v4/layout.json", "w"), indent=1, ensure_ascii=False)
    print(len(out), "prepared;", sum(1 for v in out.values() if v["ai_enhanced"]), "AI-sharpened sources")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
