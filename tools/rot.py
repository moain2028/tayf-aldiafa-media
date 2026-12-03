"""تعديل الميل: تدوير كلاسيكي (Lanczos) ثم أكبر نافذة بنسبة الشكل داخل المساحة الصالحة تحتوي صندوق الإبقاء — بلا تعبئة زوايا ولا توليد."""
import cv2, numpy as np, math
def rot_crop(img, deg, ar, box):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w/2, h/2), deg, 1.0); c, s = abs(M[0, 0]), abs(M[0, 1])
    W, H = int(w*c + h*s), int(h*c + w*s); M[0, 2] += W/2 - w/2; M[1, 2] += H/2 - h/2
    r = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)
    valid = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0
    f = max(1, int(np.ceil(max(W, H) / 900)))
    valid = cv2.erode(valid.astype(np.uint8), np.ones((4*f+1, 4*f+1), np.uint8))[::f, ::f]
    bad = np.pad(np.cumsum(np.cumsum(1 - valid, 0), 1), ((1, 0), (1, 0))); Hs, Ws = valid.shape
    l, t, rr, b = box; pts = np.array([[l*w, t*h, 1], [rr*w, t*h, 1], [l*w, b*h, 1], [rr*w, b*h, 1]]) @ M.T / f
    kx0, ky0, kx1, ky1 = pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max(); kcx, kcy = (kx0+kx1)/2, (ky0+ky1)/2
    def cut(x, y, cw, ch): return r[int(y*f):int((y+ch)*f), int(x*f):int((x+cw)*f)]
    best = None
    for cw in range(min(Ws, int(Hs*ar)), 20, -2):
        ch = int(cw/ar); xs = np.arange(0, Ws-cw+1); ys = np.arange(0, Hs-ch+1)
        if not len(xs) or not len(ys): continue
        X, Y = np.meshgrid(xs, ys)
        ok = (bad[Y+ch, X+cw] - bad[Y, X+cw] - bad[Y+ch, X] + bad[Y, X]) == 0
        if not ok.any(): continue
        d = (X+cw/2-kcx)**2 + (Y+ch/2-kcy)**2
        cont = ok & (X <= kx0+1) & (Y <= ky0+1) & (X+cw >= kx1-1) & (Y+ch >= ky1-1)
        if cont.any():
            i = np.unravel_index(np.where(cont, d, 1e18).argmin(), d.shape); return cut(X[i], Y[i], cw, ch), True
        ov = (np.minimum(X+cw, kx1)-np.maximum(X, kx0)).clip(0) * (np.minimum(Y+ch, ky1)-np.maximum(Y, ky0)).clip(0)
        i = np.unravel_index(np.where(ok, ov - 1e-3*d, -1e18).argmax(), d.shape); return cut(X[i], Y[i], cw, ch), False
