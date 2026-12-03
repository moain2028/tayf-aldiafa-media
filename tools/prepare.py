#!/usr/bin/env python3
"""prepare.py — المرحلة التحضيرية قبل tayf_images.py:
1) دمج تعديل الذكاء الاصطناعي: لا نستخدم ناتج الذكاء الاصطناعي كاملاً. نطابقه هندسياً مع الأصل (SIFT + homography)
   ثم نلصق فقط منطقة الشعار المعدّلة (قناع بحواف ناعمة) فوق الأصل، فتبقى باقي البكسلات من الصورة الحقيقية.
2) قص مسبق (precrop) بالكسور l,t,r,b لإخراج الوجوه/الشعارات/النصوص من الإطار.
3) تحسين خفيف موحّد: توازن أبيض جزئي، مستويات، تباين بسيط، إزالة تشويش خفيفة، حدّة خفيفة، دفء ذهبي بسيط. بلا تغيير محتوى ولا تكبير.
الاستخدام: python3 prepare.py plan.json --src RAW --ai AI_DIR --out prepared/
plan.json: [{"id":"097","src":"file.jpg","ai":"e097.png"|null,"ai_boxes":[[l,t,r,b],...],"keep_ellipses":[[cx,cy,rx,ry],...]|null,"feather":0.012,"inpaint_boxes":[[l,t,r,b],...]|null,"precrop":[l,t,r,b]|null,"enhance":"std"|"light"|"none"}]
"""
import json, sys, argparse
from pathlib import Path
import numpy as np, cv2

def composite_ai(orig, ai, boxes, feather=0.012, keep=None):
    h, w = orig.shape[:2]
    sift = cv2.SIFT_create(6000)
    g1 = cv2.cvtColor(ai, cv2.COLOR_BGR2GRAY); g2 = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
    k1, d1 = sift.detectAndCompute(g1, None); k2, d2 = sift.detectAndCompute(g2, None)
    m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.7 * b.distance]
    if len(good) < 40:
        raise RuntimeError(f"too few matches ({len(good)})")
    src = np.float32([k1[x.queryIdx].pt for x in good]).reshape(-1, 1, 2)
    dst = np.float32([k2[x.trainIdx].pt for x in good]).reshape(-1, 1, 2)
    H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
    warped = cv2.warpPerspective(ai, H, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    mask = np.zeros((h, w), np.float32)
    for l, t, r, b in boxes:
        mask[int(t*h):int(b*h), int(l*w):int(r*w)] = 1.0
    for cx, cy, rx, ry in (keep or []):   # مناطق تُستثنى من اللصق (وجوه/رؤوس) — تبقى بكسلاتها الأصلية
        cv2.ellipse(mask, (int(cx*w), int(cy*h)), (int(rx*w), int(ry*h)), 0, 0, 360, 0.0, -1)
    k = max(3, int(feather * max(w, h)) | 1)
    mask = cv2.GaussianBlur(mask, (k*2+1, k*2+1), 0)[..., None]
    # مطابقة لون/إضاءة المنطقة الملصوقة مع الأصل حول القناع (فرق متوسط منخفض التردد خارج الصندوق)
    ring = (cv2.dilate((mask[...,0] > 0.01).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & (mask[...,0] < 0.01)
    if ring.sum() > 500:
        diff = orig[ring].astype(np.float32).mean(0) - warped[ring].astype(np.float32).mean(0)
        warped = np.clip(warped.astype(np.float32) + diff, 0, 255)
    out = orig.astype(np.float32) * (1 - mask) + warped.astype(np.float32) * mask
    return np.clip(out, 0, 255).astype(np.uint8), int(inl.sum()), len(good)

def enhance(img, mode="std"):
    if mode == "none":
        return img
    f = img.astype(np.float32)
    # توازن أبيض جزئي (gray-world مخفف ومقيّد) — يخفف صفرة إضاءة القاعات دون تبريد الذهب
    means = f.reshape(-1, 3).mean(0); gray = means.mean()
    s = 0.35 if mode == "std" else 0.2
    gains = np.clip(1 + s * (gray / means - 1), 0.93, 1.07)
    f *= gains
    # مستويات: قص 0.3% من الطرفين على الإضاءة، ممزوج 60%
    lum = f @ np.array([0.114, 0.587, 0.299], np.float32)
    lo, hi = np.percentile(lum, [0.3, 99.7])
    if hi - lo > 40:
        st = (f - lo) * (255.0 / (hi - lo))
        f = 0.6 * st + 0.4 * f
    f = np.clip(f, 0, 255) / 255.0
    # منحنى S خفيف
    a = 0.10 if mode == "std" else 0.05
    f = f + a * (f - 0.5) * (1 - np.abs(2 * f - 1)) * 2 * 0.5
    # دفء ذهبي بسيط موحّد (BGR): +أحمر قليل، -أزرق قليل
    f[..., 2] *= 1.012; f[..., 0] *= 0.988
    out = np.clip(f * 255, 0, 255).astype(np.uint8)
    out = cv2.fastNlMeansDenoisingColored(out, None, 2, 3, 5, 15)   # إزالة تشويش الضغط بخفة
    blur = cv2.GaussianBlur(out, (0, 0), 1.0)
    out = cv2.addWeighted(out, 1.35, blur, -0.35, 0)                  # حدّة خفيفة
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("--src"); ap.add_argument("--ai"); ap.add_argument("--out")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for it in json.load(open(a.plan)):
        img = cv2.imread(str(Path(a.src) / it["src"]))
        note = ""
        if it.get("ai"):
            ai = cv2.imread(str(Path(a.ai) / it["ai"]))
            img, inl, good = composite_ai(img, ai, it["ai_boxes"], feather=it.get("feather", 0.012), keep=it.get("keep_ellipses"))
            note = f"ai-composite inliers={inl}/{good}"
        for l, t, r, b in (it.get("inpaint_boxes") or []):
            # ترميم كلاسيكي (بلا ذكاء اصطناعي) لبقايا صغيرة على سطح سادة — الصناديق بالكسور
            h, w = img.shape[:2]; m = np.zeros((h, w), np.uint8)
            m[int(t*h):int(b*h), int(l*w):int(r*w)] = 255
            img = cv2.inpaint(img, m, 5, cv2.INPAINT_TELEA); note += " +inpaint"
        if it.get("precrop"):
            h, w = img.shape[:2]; l, t, r, b = it["precrop"]
            img = img[int(t*h):int(b*h), int(l*w):int(r*w)]
        img = enhance(img, it.get("enhance", "std"))
        cv2.imwrite(str(out / f"{it['id']}.png"), img)
        print(it["id"], img.shape[1], img.shape[0], note)

if __name__ == "__main__":
    main()
