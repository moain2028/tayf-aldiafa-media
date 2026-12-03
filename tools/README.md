# الأدوات

| الملف | الوظيفة |
|---|---|
| `tayf_images.py` | scan (بصمات ومكرر) · process (قص للخانات + ماستر + نسخ ويب + بيانات ملكية + تقرير) · video (قص + كتم + MP4/WebM + غلاف). أداة Claude مع تعديلات 2026-12-03 (انظر docs/methodology.md §6). |
| `prepare.py` | قبل process: دمج تعديل الذكاء الاصطناعي في منطقة الشعار فقط + قص مسبق + تحسين خفيف. |
| `build_catalog.py` | يولّد catalog.json/csv/md. |
| `README-tayf_images-v1.md` | شرح النسخة الأصلية من الأداة (قبل التعديلات). |
| `assets/logo.png` | شعار نصي **مؤقت** للختم (الختم مُطفأ). |
| `inputs/` | مدخلات هذا التشغيل: `plan.json` (قص/تعديل/تحسين لكل صورة) · `manifest.csv` · `owner.json` · `cards.py` (بطاقات الوصف) · `excl.py` (أسباب الاستبعاد) · `videos.json` · `video_excl.json` · `scan.json` · `uniq.json` · `triage-notes.md` (ملاحظات الفرز الخام). |

## إعادة الإنتاج الكامل
```bash
python3 tools/prepare.py tools/inputs/plan.json --src originals/photos --ai catalog/ai-edits --out prepared/
python3 tools/tayf_images.py process tools/inputs/manifest.csv --src originals/photos --prepared prepared --out . --config tools/inputs/owner.json --no-originals
mv report.csv catalog/report.csv
python3 tools/build_catalog.py tools/inputs . docs/team-cards
```
ملاحظة: `build_catalog.py` يقرأ `plan.json` و`cards.py` وغيرها من المجلد الأول (`tools/inputs`). أرقام الصور في `cards.py`/`excl.py` هي ترتيبها في `uniq.json`.

تشغيل الختم لاحقاً: أضف `--watermark` بعد استبدال `assets/logo.png` بالشعار الرسمي.
