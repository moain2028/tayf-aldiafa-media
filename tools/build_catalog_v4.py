#!/usr/bin/env python3
"""build_catalog_v4.py — كتالوج المراجعة 4: catalog.json / .csv / .md من v4/cards.json + v4/layout.json + report.csv + قرارات الاستبعاد + الفيديو."""
import json, csv, sys, os, glob, hashlib, collections
RUN, REPO, TEAM = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, RUN + "/v4")
import layout as LY
C = json.load(open(f"{RUN}/v4/cards.json")); L = json.load(open(f"{RUN}/v4/layout.json")); G = json.load(open(f"{RUN}/v4/groups.json"))
GW = json.load(open(f"{RUN}/v4/group_common_width.json")); EXC = json.load(open(f"{RUN}/v4/exclusions.json"))
scan = json.load(open(f"{RUN}/scan.json")); uniq = json.load(open(f"{RUN}/uniq.json")); idx = {x["file"].split("/")[-1]: i for i, x in enumerate(uniq)}
rep = list(csv.DictReader(open(f"{REPO}/catalog/report.csv", encoding="utf-8-sig")))
byname = collections.defaultdict(list)
for r in rep: byname[r["name"]].append(r)
team = {}
for f in sorted(glob.glob(f"{TEAM}/*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8-sig")): team[r["original_name"].strip()] = (r["decision"].strip().lower(), os.path.basename(f).split("-")[1])
FLAG = {"W": "وجوه نساء ظاهرة", "ON": "الاسم القديم «الضيافة السعودية» ظاهر في المشهد الحقيقي", "FC": "وجه مغطى بملصق/دائرة من المصدر (لم يُخترع وجه تحته)",
        "DN": "اسم المشروب يحتاج تأكيد العميل", "PN": "اسم المنتج (عود) يحتاج تأكيد العميل", "NF": "علم المملكة/شعار الدولة/صور مسؤولين ظاهرة — يقرر المالك", "SRC": "مصدر الصورة يحتاج تأكيد العميل (تبدو تصويراً احترافياً منسقاً)", "CH": "أطفال ظاهرون", "GOV": "جهة حكومية — يؤكدها المالك مع العميل قبل عرضها كشريك"}
SHAPE_AR = {"P": "طولي 3:4", "P45": "طولي 4:5", "P23": "طولي 2:3", "T": "طولي 9:16", "S": "مربع 1:1", "L": "عرضي 4:3", "L32": "عرضي 3:2", "W": "عرضي 16:9", "W2": "عرضي 2:1"}
SECTION_AR = {"works-corporate": "أعمالنا — شركات ومعارض ومتاجر", "works-events": "أعمالنا — مناسبات وفعاليات", "staff-men": "الطاقم الرجالي", "staff-women": "الطاقم النسائي", "uniforms": "أزياء الطاقم",
              "coffee-corner": "ركن الضيافة", "drinks": "المشروبات", "sweets": "الحلا والمعجنات", "oud-incense": "الطيب والعود", "rentals": "التجهيزات والتأجير", "og": "صور المشاركة"}
def entry(key, name, cat, derived=None):
    c = C[key]; l = L[key]; s = next(x for x in scan if x["file"] == l["src"])
    m = byname[name]; master = next(r for r in m if r["variant"] == "master"); web = [r for r in m if r["variant"].startswith("web")]
    flags = [f for f in c["flags"].replace(" ", "").split(",") if f]
    ov = LY.OVERLAY.get(int(key)); t = team.get(l["src"], ("", ""))
    g = G[key]
    return {"new_name": name, "original_name": l["src"], "sha256": s["sha"], "status": "للمراجعة" if flags else "جاهز", "review_flags": flags, "review_reasons": [FLAG[f] for f in flags],
            "category": cat, "section_ar": SECTION_AR[cat], "group_id": g if not derived else "og", "group_shape": SHAPE_AR[l["shape"]] if not derived else "1200×630", "group_common_width": GW[g] if not derived else 1200,
            "title_ar": c["title"], "alt_ar": c["alt"], "alt_en": c["alt_en"], "description_ar": c["desc"], "keywords": c["kw"].split("|"),
            "logos_visible": c["logos"], "faces_visible": c["faces"], "ai_enhanced": "نعم" if l["ai_enhanced"] else "لا", "overlay_removed": ("نعم — " + ov_desc(int(key))) if ov else "لا",
            "crop_fraction_ltrb": l["crop_frac"], "tilt_corrected_deg": l.get("rotation_deg", 0), "enhance_strength": l.get("enhance_strength", 1), "src_width": l["src_w"], "src_height": l["src_h"], "src_bytes": s["bytes"],
            "master_file": master["file"], "master_width": int(master["width"]), "master_height": int(master["height"]), "master_bytes": int(master["bytes"]),
            "web_files": [dict(file=r["file"], width=int(r["width"]), bytes=int(r["bytes"]), quality=r["quality"], within_budget=r["within_budget"]) for r in web],
            "derived_from": derived or "", "team_decision_round1": t[0], "team_reviewer_round1": t[1]}
OVD = {23: "تعليق نصي مكتوب فوق الصورة", 31: "ختم تاريخ", 34: "ختم تاريخ", 169: "ختم تاريخ", 170: "رقم الهاتف القديم واسم «ابو سعد للضيافة السعودية» المكتوبان فوق الصورة (بالذكاء الاصطناعي تحت الحروف فقط — وافق عليه المالك 2026-12-03)", 171: "اسم «ابو سعد للضيافة السعودية» ورقم الهاتف القديم المكتوبان فوق الصورة (بالذكاء الاصطناعي تحت الحروف فقط — وافق عليه المالك 2026-12-03) + ختم تاريخ (كلاسيكي)"}
def ov_desc(i): return OVD[i]
photos = [entry(k, C[k]["name"], C[k]["cat"]) for k in sorted(C)]
for k, name in (("008", "og-home"), ("097", "og-hospitality-corner"), ("043", "og-tea-station-six-teapots")): photos.append(entry(k, name, "og", derived=C[k]["name"]))
kept_src = {p["original_name"] for p in photos}
excluded = []
for s in scan:
    if s["file"] in kept_src: continue
    t = team.get(s["file"], ("", ""))
    if s["dup"]: reason, code = f"نسخة مطابقة بالبايت لـ {s['dup']}", "X"
    else:
        e = EXC[str(idx[s["file"]])]; reason, code = e["reason"], e["code"]
    excluded.append({"original_name": s["file"], "sha256": s["sha"], "status": "مستبعد", "exclude_code": code, "exclude_reason": reason, "src_width": s["w"], "src_height": s["h"], "src_bytes": s["bytes"], "team_decision_round1": t[0]})
vids = []
vsel = {v["src"]: v for v in json.load(open(f"{RUN}/videos.json")) if os.path.exists(f"{REPO}/video/web/{v['name']}.mp4")}
VEX = json.load(open(f"{RUN}/video_excl.json"))
for f in sorted(glob.glob(f"{REPO}/originals/video/*.mp4")):
    n = os.path.basename(f); k = n[-9:-4]; b = dict(original_name=n, sha256=hashlib.sha256(open(f, "rb").read()).hexdigest(), src_bytes=os.path.getsize(f))
    if k in vsel:
        v = vsel[k]; fl = [x for x in v.get("flags", "").split(",") if x]
        vids.append({**b, "status": "للمراجعة" if fl else "جاهز", "review_reasons": [FLAG[x] for x in fl], "new_name": v["name"], "category": v["cat"], "title_ar": v["title"], "description_ar": v["desc"],
                     "trim_start_s": v["start"], "trim_duration_s": v["dur"], "audio": "محذوف", "mp4": f"video/web/{v['name']}.mp4", "mp4_bytes": os.path.getsize(f"{REPO}/video/web/{v['name']}.mp4"),
                     "webm": f"video/web/{v['name']}.webm", "webm_bytes": os.path.getsize(f"{REPO}/video/web/{v['name']}.webm"), "poster": f"video/posters/{v['name']}-poster.jpg"})
    else: vids.append({**b, "status": "مستبعد", "new_name": "", "exclude_reason": VEX[k]})
json.dump(dict(generated="2026-12-03", revision="4 — تصحيح المالك: الشعارات والوجوه والناس تبقى؛ يُزال فقط ما كُتب فوق الصورة", photos=photos, excluded=excluded, videos=vids),
          open(f"{REPO}/catalog/catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cols = ["new_name", "original_name", "sha256", "status", "review_reasons", "exclude_reason", "category", "section_ar", "group_id", "group_shape", "group_common_width", "title_ar", "alt_ar", "alt_en", "description_ar", "keywords",
        "logos_visible", "faces_visible", "ai_enhanced", "overlay_removed", "crop_fraction_ltrb", "tilt_corrected_deg", "enhance_strength", "src_width", "src_height", "src_bytes", "master_file", "master_width", "master_height", "master_bytes",
        "web_largest_avif", "web_largest_avif_bytes", "web_files_count", "derived_from", "team_decision_round1"]
with open(f"{REPO}/catalog/catalog.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader()
    for o in photos:
        av = ([x for x in o["web_files"] if x["file"].endswith(".avif")] or o["web_files"])[-1]
        w.writerow({**o, "keywords": "، ".join(o["keywords"]), "review_reasons": "؛ ".join(o["review_reasons"]), "web_largest_avif": av["file"], "web_largest_avif_bytes": av["bytes"], "web_files_count": len(o["web_files"])})
    for o in excluded: w.writerow(o)
main = [p for p in photos if not p["derived_from"]]
rc = collections.Counter(r for p in main for r in p["review_reasons"]); ec = collections.Counter(e["exclude_code"] for e in excluded)
M = ["# كتالوج صور طيف الضيافة — المراجعة 4", "",
     f"تاريخ التوليد: 2026-12-03 · الصور الواردة: {len(scan)} · المعتمدة: {len(main)} (جاهز {sum(1 for p in main if p['status']=='جاهز')} · للمراجعة {sum(1 for p in main if p['status']!='جاهز')}) + {len(photos)-len(main)} صور مشاركة مشتقة · المستبعدة: {len(excluded)} · الفيديو: {sum(1 for v in vids if v['status']!='مستبعد')} من {len(vids)}", "",
     "> الشعارات والوجوه والناس باقية في الصور كما هي. أزيل فقط ما كُتب فوق الصورة (رقم/اسم/تعليق/ختم تاريخ). «للمراجعة» = الصورة مُعالَجة ومسلَّمة، والقرار للمالك.", "",
     "## أسباب «للمراجعة»", ""] + [f"- {r}: {n}" for r, n in rc.most_common()] + ["", "## الصور المعتمدة حسب القسم", ""]
bysec = collections.defaultdict(list)
for p in photos: bysec[p["category"]].append(p)
for cat in ["works-corporate", "works-events", "coffee-corner", "staff-men", "staff-women", "uniforms", "drinks", "sweets", "oud-incense", "rentals", "og"]:
    M += [f"### {SECTION_AR[cat]} ({len(bysec[cat])})", ""]
    for o in sorted(bysec[cat], key=lambda p: (p["group_id"], p["new_name"])):
        av = ([x for x in o["web_files"] if x["file"].endswith(".avif")] or o["web_files"])[-1]
        M += [f"#### `{o['new_name']}`", f"- **الحالة:** {o['status']}" + (f" — {'؛ '.join(o['review_reasons'])}" if o["review_reasons"] else ""),
              f"- **العنوان:** {o['title_ar']}", f"- **الوصف:** {o['description_ar']}", f"- **alt عربي:** {o['alt_ar']}", f"- **alt إنجليزي:** {o['alt_en']}", f"- **الكلمات المفتاحية:** {'، '.join(o['keywords'])}",
              f"- **الشعارات الظاهرة:** {o['logos_visible']} · **الوجوه الظاهرة:** {o['faces_visible']}",
              f"- **تحسين الدقة بالذكاء الاصطناعي:** {o['ai_enhanced']} · **كتابة مضافة أزيلت:** {o['overlay_removed']}",
              f"- **المجموعة:** `{o['group_id']}` ({o['group_shape']}، العرض الموحّد {o['group_common_width']}px)" + (f" · مشتقة من `{o['derived_from']}`" if o["derived_from"] else ""),
              f"- **الأصل:** `{o['original_name']}` ({o['src_width']}×{o['src_height']}، {o['src_bytes']//1024}KB) → **الماستر:** {o['master_width']}×{o['master_height']} ({o['master_bytes']//1024}KB) → **أكبر نسخة ويب:** {av['width']}px ({av['bytes']//1024}KB)",
              f"- **البصمة:** `{o['sha256']}`", ""]
M += ["## الصور المستبعدة", "", "| الأصل | السبب |", "|---|---|"] + [f"| `{e['original_name']}` | {e['exclude_reason']} |" for e in excluded]
M += ["", "## الفيديو", "", "| الاسم الجديد | الحالة | الأصل | القص | MP4 | WebM | الوصف |", "|---|---|---|---|---|---|---|"]
for v in vids:
    if v["status"] != "مستبعد": M.append(f"| `{v['new_name']}` | {v['status']}{' — ' + '؛ '.join(v['review_reasons']) if v['review_reasons'] else ''} | `{v['original_name']}` | من {v['trim_start_s']}ث لمدة {v['trim_duration_s']}ث، بلا صوت | {v['mp4_bytes']//1024}KB | {v['webm_bytes']//1024}KB | {v['description_ar']} |")
M += ["", "### فيديوهات مستبعدة", "", "| الأصل | السبب |", "|---|---|"] + [f"| `{v['original_name']}` | {v['exclude_reason']} |" for v in vids if v["status"] == "مستبعد"]
open(f"{REPO}/catalog/catalog.md", "w", encoding="utf-8").write("\n".join(M) + "\n")
print(len(scan), len(main), len(photos) - len(main), len(excluded), dict(ec), dict(rc), sum(1 for v in vids if v["status"] != "مستبعد"))
