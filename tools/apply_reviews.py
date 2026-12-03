"""تطبيق مراجعات الفريق للبطاقات بعد التحقق من كل تعديل على الصورة. يكتب v4/cards.json وسجل القرارات."""
import csv, json, sys, os, collections
RUN, REV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
C = json.load(open(f"{RUN}/v4/cards.before-review.json"))
F = {"file_name": "name", "title_ar": "title", "alt_ar": "alt", "alt_en": "alt_en", "description_ar": "desc", "keywords": "kw", "logos": "logos", "faces": "faces"}
REJ = "reject"
# (id, field) -> ("reject", سبب) أو ("mod", القيمة المطبّقة, سبب). ما لم يُذكر هنا طُبّق كما اقتُرح بعد مطابقته للصورة.
D = {
 ("045", "description_ar"): (REJ, "بالتكبير: الذراع الممدودة بالكوب هي القريبة من الكاميرا وهو متجه ليمين الصورة، أي يمينه؛ ويساره على مقبض الإبريق. الوصف الحالي «بيده اليمنى» باقٍ، وأكّده المالك في 2026-12-03"),
 ("059", "description_ar"): ("mod", "لقطة كاملة لمباشر بالدقلة السوداء بتطريز فضي على الصدر والأكمام وشماغ أحمر وكمامة وقفازات سوداء، أمامه صينية بإطار ذهبي ومقابض فضية عليها ترمس ذهبي وكاسات زجاجية، وخلفه كنبة خضراء وصور معلّقة.", "الصينية إطارها ذهبي ومقابضها فضية، فلا هي ذهبية كلها ولا فضية كلها"),
 ("036", "logos"): ("mod", "ودي ستورز (واضح، على رول أب)، كرتون منتج على الطاولة علامته غير مقروءة بوضوح", "«ودي ستورز» ثابتة؛ BLACK+DECKER لم تُقرأ عند التكبير (المقروء: 135 BAR / High Pressure Washer)"),
 ("062", "description_ar"): ("mod", "مباشران بالدقلة السوداء المطرّزة والشماغ وكمامات وقفازات، ووشاحين أخضرين عليهما شعار اليوم الوطني «عزنا بطبعنا»، يقفان خلف صينية تمر بين ترمسين ذهبيين وأكواب صغيرة.", "الدقلة والكمامات والقفازات ثابتة؛ الرقم 95 غير مقروء على الوشاح في هذه الصورة"),
 ("062", "logos"): ("mod", "شعار اليوم الوطني «عزنا بطبعنا» على الوشاحين (واضح)", "الرقم 95 غير مقروء في هذه الصورة"),
 ("012", "file_name"): ("mod", "mabkhara-clear-glasses-gold-tray", "صُحّح الخطأ (كاسات لا فناجيل، والكريستال غير مثبت) مع إبقاء كلمة البحث mabkhara"),
 ("023", "description_ar"): ("mod", "كنبة مرتفعة بإطار أسود وتنجيد فاتح بنقش السدو الأحمر والأسود ووسائد مطابقة، وشراشيب ملوّنة على الحافة السفلية، مصوّرة من الأمام.", "المراجع نظر في الأصل؛ الكتابة أزيلت من الماستر فلا تُذكر في الوصف. أُخذت الشراشيب وحُذفت ملاحظة المعالجة"),
 ("043", "logos"): ("mod", "Sultan على علبة بيضاء خلف الأباريق (جزئي، علامة منتج)", "الكلمة مقروءة على علبة مناديل، علامة منتج لا جهة"),
 ("118", "file_name"): ("mod", "milk-tea-glass-teapots-gold-stands-white-counter", "اسم المنتج باقٍ (من خدمات العميل) مع علامة تأكيد؛ حُذف herbal وmarble غير المثبتين"),
 ("118", "alt_ar"): ("mod", "صف أباريق زجاجية بمقابض وقواعد ذهبية فيها شاي حليب ومشروبات صفراء وداكنة على سطح أبيض", "أُبقي اسم المشروب مع علامة التأكيد، وأُخذ وصف الشكل"),
 ("118", "alt_en"): ("mod", "A row of glass teapots with gold handles and stands holding milk tea and yellow and dark drinks on a white counter", "مطابقة للعربي"),
 ("118", "keywords"): ("mod", "شاي حليب|أباريق زجاجية|مشروبات ساخنة|ركن مشروبات|ضيافة", "أُبقي «شاي حليب» مع علامة التأكيد وحُذف «كرك»"),
 ("125", "logos"): ("mod", "LEE على الكيس أسفل الصينية (واضح)؛ الكتابة الأصغر غير مقروءة", "الاسم الإنجليزي ثابت؛ لا يُضاف نقل عربي غير ظاهر في الصورة"),
 ("126", "file_name"): (REJ, "لا خطأ ثابت في الاسم؛ «عصير» من خدمات العميل فبقي الاسم وأضيفت علامة «اسم المشروب يحتاج تأكيد العميل»"),
 ("126", "alt_ar"): (REJ, "بقي «عصير» مع علامة التأكيد"), ("126", "alt_en"): (REJ, "بقي juice مع علامة التأكيد"),
 ("126", "title_ar"): (REJ, "بقي «عصائر» مع علامة التأكيد"), ("126", "keywords"): (REJ, "بقيت كلمات البحث مع علامة التأكيد"),
 ("126", "description_ar"): ("mod", "مباشرة بزي رمادي وقفازات دانتيل بيضاء تحمل صينية بسطح عاكس عليها كاسات ذات خصر ضيق فيها عصير أحمر وآخر برتقالي.", "أُخذت الصياغة وبقي «عصير» مع علامة التأكيد"),
 ("135", "file_name"): ("mod", "milk-tea-seven-glass-cups-clear-tray", "صُحّح العدد وبقي اسم المنتج مع علامة التأكيد"),
 ("135", "alt_ar"): ("mod", "سبعة أكواب زجاجية بشاي الحليب على صحون فوق صينية شفافة مع وردة بيضاء", "العدد سبعة ثابت؛ بقي اسم المشروب مع علامة التأكيد"),
 ("135", "alt_en"): ("mod", "Seven glass cups of milk tea on saucers on a clear tray with a white rose", "مطابقة للعربي"),
 ("135", "description_ar"): ("mod", "مباشرة بزي أبيض (بلا وجه) تحمل صينية شفافة عليها سبعة أكواب زجاجية مضلّعة بشاي الحليب على صحون زجاجية، وبجانبها وردة بيضاء.", "صُحّح العدد من ثمانية إلى سبعة"),
 ("135", "title_ar"): (REJ, "بقي «شاي بالحليب» مع علامة التأكيد"),
 ("135", "keywords"): ("mod", "شاي حليب|مشروبات ساخنة|أكواب زجاجية|ضيافة نسائية|منيو", "حُذف «كرك» وبقي «شاي حليب» مع علامة التأكيد"),
 ("136", "file_name"): ("mod", "sahlab-seven-white-cups-clear-tray", "بقي sahlab مع علامة التأكيد؛ حُذف pistachio غير المثبت وأضيف العدد"),
 ("136", "alt_ar"): ("mod", "سبعة أكواب بيضاء بمشروب أبيض كريمي بتزيين أخضر على صينية شفافة مع وردة بيضاء", "حُذف «الفستق» و«حليبي» غير المثبتين وأضيف العدد"),
 ("136", "alt_en"): ("mod", "Seven white cups of a creamy white drink with green garnish on a clear tray with a white rose", "مطابقة للعربي"),
 ("136", "title_ar"): (REJ, "بقي «سحلب» مع علامة التأكيد"),
 ("136", "keywords"): ("mod", "سحلب|مشروبات ساخنة|أكواب بيضاء|ضيافة نسائية|منيو", "حُذف «فستق» وبقي «سحلب» مع علامة التأكيد"),
 ("159", "logos"): ("mod", "deem على الجهاز (واضح، علامة الجهاز)، اكتفاء iktva على لافتة المعرض المعلّقة (واضح)", "iktva ثابتة بالتكبير؛ صياغة أقصر"),
 ("166", "file_name"): (REJ, "لا خطأ ثابت؛ «العود» من خدمات العميل فبقي الاسم وأضيفت علامة «اسم المنتج يحتاج تأكيد العميل»"),
 ("166", "keywords"): (REJ, "بقيت «عود وبخور» مع علامة التأكيد"),
 ("186", "file_name"): ("mod", "high-angle-majlis-blue-carpets-night", "حُذف aerial وبقيت night المفيدة للبحث"),
}
ADD_FLAGS = {"118": "DN", "126": "DN", "135": "DN", "136": "DN", "166": "PN", "043": "DN", "116": "DN", "117": "DN"}
log = []; st = collections.defaultdict(collections.Counter)
for rv in ("gemini", "gpt", "claude"):
    for r in csv.DictReader(open(f"{REV}/{rv}.csv", encoding="utf-8-sig")):
        k = r["id"].strip().zfill(3); f = r["field"].strip(); d = D.get((k, f))
        if d and d[0] == REJ: dec, val, why = "مرفوض", C[k][F[f]], d[1]
        elif d: dec, val, why = "طُبّق معدّلاً", d[1], d[2]
        else: dec, val, why = "طُبّق", r["suggested"].strip(), "مطابق للصورة"
        C[k][F[f]] = val; st[rv][dec] += 1
        log.append(dict(reviewer=rv, id=k, original_name=r["original_name"], field=f, decision=dec, applied_value=val, note=why, reviewer_reason=r["reason"]))
# ملاحظات المعالجة الداخلية تخرج من الوصف (الإزالة مسجّلة في عمود overlay_removed)
import re
for k, c in C.items():
    c["desc"] = re.sub(r"\s*أزيل[^.]*\.\s*$", "", c["desc"]).strip(); c["desc"] = c["desc"].replace(" يُرجَّح أنه سحلب.", "")
    c["logos"] = c["logos"].replace("(قراءة غير مؤكدة)", "(غير مقروء بوضوح)").replace(" بحسب قراءة الزميل", "")
for k, f in ADD_FLAGS.items():
    fl = [x for x in C[k]["flags"].replace(" ", "").split(",") if x]
    if f not in fl: fl.append(f)
    C[k]["flags"] = ",".join(fl)
names = collections.Counter(c["name"] for c in C.values()); dup = [n for n, v in names.items() if v > 1]
assert not dup, dup
bad = [k for k, c in C.items() if re.search(r"أزيل|قراءة الزميل|يُرجَّح", c["desc"] + c["logos"])]; assert not bad, bad
json.dump(C, open(f"{RUN}/v4/cards.json", "w"), ensure_ascii=False, indent=1)
os.makedirs(OUT, exist_ok=True)
with open(f"{OUT}/applied.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, log[0].keys()); w.writeheader(); w.writerows(log)
for rv in st: print(rv, dict(st[rv]), sum(st[rv].values()))
B = json.load(open(f"{RUN}/v4/cards.before-review.json"))
print("renamed:", [(k, B[k]["name"], C[k]["name"]) for k in C if B[k]["name"] != C[k]["name"]])
print("meta changed:", len([k for k in C if (B[k]["name"], B[k]["title"], B[k]["alt"]) != (C[k]["name"], C[k]["title"], C[k]["alt"])]))
