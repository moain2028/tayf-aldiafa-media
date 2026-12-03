"""إزالة الكتابة المضافة بطرق كلاسيكية فقط (بدون أي توليد بالذكاء الاصطناعي): قناع للحروف ثم تعبئة خطية من البكسلات الأصلية المجاورة."""
import cv2, numpy as np
def tophat_mask(img, box, k=17, thr=6, dil=7):
    h, w = img.shape[:2]; l, t, r, b = box; x0, y0, x1, y1 = int(l*w), int(t*h), int(r*w), int(b*h)
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    full = np.zeros((h, w), np.uint8); full[y0:y1, x0:x1] = cv2.dilate((th > thr).astype(np.uint8)*255, np.ones((dil, dil), np.uint8))
    return full
def white_mask(img, box, thr=225, dil=7, shadow=True):
    """حروف بيضاء صريحة مع ظلها الداكن"""
    h, w = img.shape[:2]; l, t, r, b = box; x0, y0, x1, y1 = int(l*w), int(t*h), int(r*w), int(b*h)
    roi = img[y0:y1, x0:x1]; m = (roi.min(axis=2) > thr).astype(np.uint8)*255
    m = cv2.dilate(m, np.ones((dil, dil), np.uint8))
    full = np.zeros((h, w), np.uint8); full[y0:y1, x0:x1] = m
    return full
def _fill1(img, mask, axis):
    out = img.astype(np.float32).copy(); m = mask > 0; dist = np.full(m.shape, 1e9, np.float32)
    if axis == 1: out = out.transpose(1, 0, 2).copy(); m = m.T; dist = dist.T.copy()
    H = m.shape[0]
    for x in np.where(m.any(axis=0))[0]:
        ys = np.where(m[:, x])[0]
        for rn in np.split(ys, np.where(np.diff(ys) > 1)[0]+1):
            a, b = rn[0]-1, rn[-1]+1
            if a < 0 and b >= H: continue
            va = out[max(a-1, 0):a+1, x].mean(axis=0) if a >= 0 else out[b, x]
            vb = out[b:min(b+1, H-1)+1, x].mean(axis=0) if b < H else va
            if a < 0: va = vb
            n = len(rn); t = (np.arange(1, n+1)/(n+1))[:, None]
            out[rn, x] = va*(1-t)+vb*t; dist[rn, x] = n
    if axis == 1: out = out.transpose(1, 0, 2); dist = dist.T
    return out, dist
def fill(img, mask, mode="v"):
    if mode == "v": out, _ = _fill1(img, mask, 0)
    elif mode == "h": out, _ = _fill1(img, mask, 1)
    else:   # الأقصر من الاتجاهين لكل بكسل
        a, da = _fill1(img, mask, 0); b, db = _fill1(img, mask, 1)
        wa = (1/da**2)[..., None]; wb = (1/db**2)[..., None]; out = (a*wa+b*wb)/(wa+wb)
    rng = np.random.default_rng(1); noise = rng.normal(0, 1.2, img.shape[:2])[..., None]
    mm = cv2.GaussianBlur(mask, (0, 0), 1.0)[..., None]/255.
    res = img*(1-mm)+(out+noise)*mm
    return np.clip(res, 0, 255).astype(np.uint8)

def stroke_mask(img, box, v=200, s=60, dil=15):
    """قناع حروف الكتابة المضافة فقط (أبيض + حدّها الداكن بالتمديد) داخل الصندوق — لا يشمل باقي الصندوق."""
    h, w = img.shape[:2]; l, t, r, b = box; x0, y0, x1, y1 = int(l*w), int(t*h), int(r*w), int(b*h)
    hsv = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 2] > v) & (hsv[..., 1] < s)).astype(np.uint8)*255
    big = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((21, 21), np.uint8))      # مساحات بيضاء عريضة (ثوب/جدار) ليست حروفاً
    m = cv2.subtract(m, cv2.dilate(big, np.ones((5, 5), np.uint8)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    full = np.zeros((h, w), np.uint8); full[y0:y1, x0:x1] = cv2.dilate(m, np.ones((dil, dil), np.uint8))
    return full

def paste_under_mask(orig, ai, mask, keep=None, feather=2.0):
    """يطابق النسخة المعدّلة هندسياً مع الأصل ثم يأخذ منها البكسلات الواقعة تحت القناع فقط؛ كل ما عداها بكسلات الأصل."""
    h, w = orig.shape[:2]
    sift = cv2.SIFT_create(6000)
    k1, d1 = sift.detectAndCompute(cv2.cvtColor(ai, cv2.COLOR_BGR2GRAY), None); k2, d2 = sift.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.7*b.distance]
    H, inl = cv2.findHomography(np.float32([k1[x.queryIdx].pt for x in good]).reshape(-1, 1, 2), np.float32([k2[x.trainIdx].pt for x in good]).reshape(-1, 1, 2), cv2.RANSAC, 3.0)
    warped = cv2.warpPerspective(ai, H, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    m = mask.copy()
    for cx, cy, rx, ry in (keep or []):
        cv2.ellipse(m, (int(cx*w), int(cy*h)), (int(rx*w), int(ry*h)), 0, 0, 360, 0, -1)
    ring = (cv2.dilate(m, np.ones((31, 31), np.uint8)) > 0) & (m == 0)
    warped = np.clip(warped + (orig[ring].astype(np.float32).mean(0) - warped[ring].mean(0)), 0, 255)
    a = cv2.GaussianBlur(m, (0, 0), feather)[..., None]/255.
    a = a * (cv2.dilate(m, np.ones((7, 7), np.uint8)) > 0)[..., None]      # لا يتجاوز التدرّج 3 بكسلات خارج القناع
    out = np.clip(orig*(1-a)+warped*a, 0, 255).astype(np.uint8)
    return out, m
