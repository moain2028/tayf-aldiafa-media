#!/usr/bin/env python3
"""build_catalog.py — يبني catalog.json / catalog.csv / catalog.md من: بطاقات الصور (cards.py)، أسباب الاستبعاد (excl.py)،
خطة التحضير (plan.json)، تقرير الأداة (catalog/report.csv)، مقاطع الفيديو (videos.json) وبطاقات الفريق (team-cards/*.csv)."""
import json, csv, sys, os, glob, hashlib, collections
RUN, REPO, TEAM = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, RUN)
from cards import CARDS, EXTRA_SLOTS
from excl import EX, CODES
scan = json.load(open(f"{RUN}/scan.json")); uniq = json.load(open(f"{RUN}/uniq.json"))
plan = {it["id"]: it for it in json.load(open(f"{RUN}/plan.json"))}
rep = list(csv.DictReader(open(f"{REPO}/catalog/report.csv", encoding="utf-8-sig")))
team = {}
for f in sorted(glob.glob(f"{TEAM}/*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        team[r["original_name"].strip()] = (r["decision"].strip().lower(), r["exclude_reason"].strip(), os.path.basename(f).split("-")[1])
idx = {x["file"]: i for i, x in enumerate(uniq)}
extra = collections.defaultdict(list)
for i, name, cat, slot, foc in EXTRA_SLOTS: extra[i].append(name)
out = []
for s in scan:
    f = s["file"]; t = team.get(f, ("", "", ""))
    base = dict(original_name=f, sha256=s["sha"], src_width=s["w"], src_height=s["h"], src_bytes=s["bytes"],
                team_decision=t[0], team_reviewer=t[2], team_exclude_reason=t[1])
    if s["dup"]:
        out.append({**base, "status": "مستبعد", "exclude_reason": f"نسخة مطابقة بالبايت لـ {s['dup']}", "new_name": ""}); continue
    i = idx[f]; key = f"{i:03d}"
    if key in CARDS:
        c = CARDS[key]; p = plan[key]
        m = [r for r in rep if r["name"] == c[0]]
        master = next(r for r in m if r["variant"] == "master")
        web = [r for r in m if r["variant"].startswith("web")]
        orig = next(r for r in m if r["variant"] == "original")
        handled = "معدّل بالذكاء الاصطناعي (المنطقة فقط)" if p.get("ai") else ("قص" if p.get("precrop") else "لا شيء")
        out.append({**base, "status": c[12], "exclude_reason": "", "new_name": c[0], "category": c[1], "site_slot": c[4], "slot_type": c[2],
                    "title_ar": c[5], "alt_ar": c[6], "alt_en": c[7], "description_ar": c[8], "keywords": c[9].split("|"),
                    "faces": c[10], "logos": c[11], "logo_handling": handled,
                    "precrop_fraction_ltrb": p.get("precrop") or "", "slot_crop_px": master["crop"], "slot_target": master["slot_target"],
                    "master_file": master["file"], "master_width": int(master["width"]), "master_height": int(master["height"]), "master_bytes": int(master["bytes"]),
                    "slot_coverage_note": orig["notes"],
                    "web_files": [dict(file=r["file"], width=int(r["width"]), bytes=int(r["bytes"]), quality=r["quality"], within_budget=r["within_budget"]) for r in web],
                    "also_as": extra.get(key, [])})
    else:
        codes = EX[i].split()
        out.append({**base, "status": "مستبعد", "exclude_reason": "؛ ".join(CODES[c] for c in codes), "exclude_codes": codes, "new_name": ""})
# صور المشاركة (OG) المشتقة من صور معتمدة — كل واحدة سطر مستقل في الكتالوج
byid = {}
for o in out:
    if o.get("new_name"): byid[o["new_name"]] = o
for i, name, cat, slot, foc in EXTRA_SLOTS:
    c = CARDS[i]; parent = byid[c[0]]
    m = [r for r in rep if r["name"] == name]
    master = next(r for r in m if r["variant"] == "master"); web = [r for r in m if r["variant"].startswith("web")]
    note = "مقصوصة من صورة تحتاج إذن الطاقم للوجوه — لا تُنشر قبل الإذن" if parent["status"] != "جاهز" else "مقصوصة من صورة جاهزة"
    out.append({"original_name": parent["original_name"], "sha256": parent["sha256"], "src_width": parent["src_width"], "src_height": parent["src_height"], "src_bytes": parent["src_bytes"],
                "team_decision": "", "team_reviewer": "", "team_exclude_reason": "", "derived_from": parent["new_name"],
                "status": parent["status"], "exclude_reason": "", "new_name": name, "category": "og", "site_slot": "og.jpg (صورة المشاركة 1200×630)", "slot_type": "og",
                "title_ar": parent["title_ar"], "alt_ar": parent["alt_ar"], "alt_en": parent["alt_en"], "description_ar": parent["description_ar"] + " — " + note + ".",
                "keywords": parent["keywords"], "faces": parent["faces"], "logos": parent["logos"], "logo_handling": parent["logo_handling"],
                "precrop_fraction_ltrb": parent["precrop_fraction_ltrb"], "slot_crop_px": master["crop"], "slot_target": master["slot_target"],
                "master_file": master["file"], "master_width": int(master["width"]), "master_height": int(master["height"]), "master_bytes": int(master["bytes"]),
                "slot_coverage_note": next(r for r in m if r["variant"] == "original")["notes"],
                "web_files": [dict(file=r["file"], width=int(r["width"]), bytes=int(r["bytes"]), quality=r["quality"], within_budget=r["within_budget"]) for r in web], "also_as": []})
vids = []
vsel = {v["src"]: v for v in json.load(open(f"{RUN}/videos.json")) if os.path.exists(f"{REPO}/video/web/{v['name']}.mp4")}
for f in sorted(glob.glob(f"{REPO}/originals/video/*.mp4")):
    n = os.path.basename(f); k = n[-9:-4]; h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    b = dict(original_name=n, sha256=h, src_bytes=os.path.getsize(f))
    if k in vsel:
        v = vsel[k]
        vids.append({**b, "status": "جاهز", "new_name": v["name"], "category": v["cat"], "title_ar": v["title"], "description_ar": v["desc"],
                     "trim_start_s": v["start"], "trim_duration_s": v["dur"], "audio": "محذوف",
                     "mp4": f"video/web/{v['name']}.mp4", "mp4_bytes": os.path.getsize(f"{REPO}/video/web/{v['name']}.mp4"),
                     "webm": f"video/web/{v['name']}.webm", "webm_bytes": os.path.getsize(f"{REPO}/video/web/{v['name']}.webm"),
                     "poster": f"video/posters/{v['name']}-poster.jpg"})
    else:
        vids.append({**b, "status": "مستبعد", "new_name": "", "exclude_reason": VEX.get(k, "") if (VEX := json.load(open(f"{RUN}/video_excl.json"))) else ""})
os.makedirs(f"{REPO}/catalog", exist_ok=True)
json.dump(dict(generated="2026-12-03", revision="2 (استرجاع صور الشعارات + صور OG)", photos=out, videos=vids), open(f"{REPO}/catalog/catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cols = ["new_name", "original_name", "sha256", "status", "exclude_reason", "category", "site_slot", "slot_type", "title_ar", "alt_ar", "alt_en", "description_ar", "keywords",
        "faces", "logos", "logo_handling", "precrop_fraction_ltrb", "slot_crop_px", "slot_target", "src_width", "src_height", "src_bytes", "master_file", "master_width", "master_height", "master_bytes",
        "web_avif_largest", "web_avif_largest_bytes", "web_files_count", "slot_coverage_note", "team_decision", "team_reviewer", "team_exclude_reason"]
with open(f"{REPO}/catalog/catalog.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader()
    for o in out:
        r = dict(o)
        if o.get("web_files"):
            av = ([x for x in o["web_files"] if x["file"].endswith(".avif")] or o["web_files"])[-1]
            r.update(web_avif_largest=av["file"], web_avif_largest_bytes=av["bytes"], web_files_count=len(o["web_files"]), keywords="، ".join(o["keywords"]))
        w.writerow(r)
kept = [o for o in out if o["status"] != "مستبعد"]; exc = [o for o in out if o["status"] == "مستبعد"]
nsrc = len([o for o in out if not o.get("derived_from")]); nkept = len([o for o in kept if not o.get("derived_from")])
L = ["# كتالوج صور طيف الضيافة", "", f"تاريخ التوليد: 2026-12-03 · الصور الواردة: {nsrc} · المعتمدة: {nkept} (+ {len(kept)-nkept} صور مشاركة OG مشتقة منها) · المستبعدة: {len(exc)} · مقاطع الفيديو المختارة: {sum(1 for v in vids if v['status']=='جاهز')} من {len(vids)}", "",
     "> كل الأوصاف مكتوبة بعد معاينة الصورة نفسها. لا أسماء مدن ولا أسماء جهات. المشروبات التي لا تحمل لوحة باسمها وُصفت بما يظهر فقط.", "", "## الصور المعتمدة", ""]
bycat = collections.defaultdict(list)
for o in kept: bycat[o["category"]].append(o)
for cat in sorted(bycat):
    L += [f"### {cat}", ""]
    for o in bycat[cat]:
        av = ([x for x in o["web_files"] if x["file"].endswith(".avif")] or o["web_files"])[-1]
        L += [f"#### `{o['new_name']}`", f"- **الحالة:** {o['status']}", f"- **العنوان:** {o['title_ar']}", f"- **الوصف:** {o['description_ar']}",
              f"- **alt عربي:** {o['alt_ar']}", f"- **alt إنجليزي:** {o['alt_en']}", f"- **الكلمات المفتاحية:** {'، '.join(o['keywords'])}",
              f"- **الخانة:** {o['site_slot']} (نوع القص: {o['slot_type']})" + (f" · نسخ إضافية: {', '.join(o['also_as'])}" if o['also_as'] else ""),
              f"- **وجوه:** {o['faces']} · **شعارات:** {o['logos']} · **المعالجة:** {o['logo_handling']}",
              f"- **الأصل:** `{o['original_name']}`" + (f" (مشتقة من `{o['derived_from']}`)" if o.get("derived_from") else "") + f" ({o['src_width']}×{o['src_height']}، {o['src_bytes']//1024}KB) → **الماستر:** {o['master_width']}×{o['master_height']} ({o['master_bytes']//1024}KB) → **أكبر نسخة ويب:** {av['width']}px ({av['bytes']//1024}KB)",
              f"- **البصمة:** `{o['sha256']}`"] + ([f"- **تنبيه المقاس:** {o['slot_coverage_note']}"] if o["slot_coverage_note"] else []) + [""]
L += ["## الصور المستبعدة", "", "| الأصل | السبب | رأي الزميل |", "|---|---|---|"]
for o in exc: L.append(f"| `{o['original_name']}` | {o['exclude_reason']} | {o['team_decision']} |")
L += ["", "## الفيديو", "", "| الاسم الجديد | الأصل | القص | MP4 | WebM | الوصف |", "|---|---|---|---|---|---|"]
for v in vids:
    if v["status"] == "جاهز": L.append(f"| `{v['new_name']}` | `{v['original_name']}` | من {v['trim_start_s']}ث لمدة {v['trim_duration_s']}ث، بلا صوت | {v['mp4_bytes']//1024}KB | {v['webm_bytes']//1024}KB | {v['description_ar']} |")
L += ["", "### فيديوهات مستبعدة", "", "| الأصل | السبب |", "|---|---|"]
for v in vids:
    if v["status"] != "جاهز": L.append(f"| `{v['original_name']}` | {v['exclude_reason']} |")
open(f"{REPO}/catalog/catalog.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(nsrc, nkept, len(kept)-nkept, len(exc), len(vids))
