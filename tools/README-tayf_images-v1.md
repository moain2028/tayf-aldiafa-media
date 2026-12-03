# أداة معالجة صور «طيف الضيافة»

سكربت واحد بلغة Python: `tayf_images.py`. يقص ويصغّر ويضغط فقط. لا تكبير، ولا ذكاء اصطناعي، ولا تعديل لمحتوى الصورة.

## التثبيت (مرة وحدة)

```bash
pip install "pillow>=11.3" imagehash          # Pillow 11.3+ فيه AVIF مدمج
sudo apt install libimage-exiftool-perl ffmpeg # macOS: brew install exiftool ffmpeg
```

## التشغيل

```bash
# 1) فحص المجلد كله قبل الفرز: بصمة SHA-256 + المكرر بالبايت + المتقارب بصريًا (pHash)
python3 tayf_images.py scan raw/ --out out/scan.csv

# 2) المعالجة حسب الـ manifest
python3 tayf_images.py process manifest.csv --src raw/ --out out/ [--config owner.json]

# 3) فيديو: قص + حذف الصوت + MP4 H.264 + WebM VP9 + صورة غلاف
python3 tayf_images.py video clip.mov --name coffee-pour --start 3 --duration 8 --out out/
```

## الـ manifest (CSV أو JSON)

| العمود | المعنى |
|---|---|
| `src` | اسم الملف الخام |
| `name` | الاسم الجديد (بالإنجليزي، بشرطات) |
| `category` | مجلد الإخراج داخل masters/ و web/ |
| `slot` | الخانة: `bg` `card` `product` `section` `event` `fashion` `menu` `og`، أو نسبة عامة `r9x16` `r16x9` `r21x9` `r3x4` `r4x5` `r1x1` |
| `focus` | نقطة التركيز: `center` (افتراضي)، `top` `bottom` `left` `right`، أو `auto` (أغنى منطقة بالتفاصيل)، أو إحداثيات `"0.5,0.4"` من 0 إلى 1 |
| `title` / `alt` | عنوان ووصف يُكتبان داخل الملف (IPTC/XMP) |

صورة وحدة ممكن تتكرر بعدة صفوف لخانات مختلفة (مثل خانة مناسبات + OG).

## مقاسات الخانات

| الخانة | المقاس | | الخانة | المقاس |
|---|---|---|---|---|
| bg خلفيات 9:16 | 1152×2048 | | event مناسبات | 1800×1200 |
| card بطاقات | 1000×1325 | | fashion أزياء | 624×1248 |
| product منتجات | 1000×753 | | menu منيو | 1000×1000 |
| section أقسام | 1360×1712 | | og | 1200×630 |

المقاس سقف: إذا الأصل أصغر، يطلع الماستر بنفس النسبة بالضبط وبأكبر مقاس يسمح فيه الأصل، ويُكتب تنبيه في التقرير بنسبة التغطية.

## المخرجات

```
out/
  originals/<name>.jpg          الأصل بايت ببايت (بصمته في report.csv)
  masters/<category>/<name>.jpg JPEG جودة 92، 4:4:4، بنسبة الخانة، بدون ختم  ← هذا اللي يدخل Astro
  web/<category>/<name>-<w>.{avif,webp,jpg}  عروض 480/768/1080/1280 (لا تكبير)، مع الختم
  report.csv                    لكل ملف: الأبعاد، الحجم قبل/بعد، الجودة، الحد، ضمن الحد؟، القصة، الملاحظات
```

- **التنظيف:** تصحيح الاتجاه من EXIF، ثم تحويل إلى sRGB، ثم حذف كل البيانات (EXIF، GPS، الجهاز، الصورة المصغّرة المضمّنة). يبقى فقط ملف ألوان sRGB.
- **بيانات الملكية** (في الماستر ونسخ الويب): IPTC (By-line، CopyrightNotice، Credit، Source، City، Province، Country) + XMP (Creator، Rights، WebStatement، CopyrightOwnerName، LicensorURL، الموقع) + Artist/Copyright. AVIF وWebP لا يدعمان IPTC، فيأخذان نفس البيانات بصيغة XMP. تتعدل من `owner.json`.
- **الختم:** شعار + `tayfaldiafa.com` في الزاوية السفلية اليمنى بشفافية 30%. الشعار من `assets/logo.png` (حاليًا شعار نصي مؤقت بخط أميري؛ استبدله بملف الشعار الرسمي PNG شفاف بنفس الاسم).
- **الضغط:** بحث ثنائي عن أعلى جودة تحت الحد (واجهة 200KB، بطاقة 80KB، عرض 480 = مصغّرة 30KB)، مع حد أدنى للجودة (AVIF 32، WebP 45، JPEG 50) حتى لا تتخرب الصورة. إذا ما وصل للحد عند الحد الأدنى يكتب `NO` في التقرير بدل ما يضحّي بالجودة.

## owner.json (اختياري)

```json
{
  "owner": "طيف الضيافة",
  "owner_en": "Tayf Al-Diafa",
  "copyright": "© 2026 طيف الضيافة — جميع الحقوق محفوظة. tayfaldiafa.com",
  "website": "https://tayfaldiafa.com",
  "city": "الدمام",
  "province": "المنطقة الشرقية",
  "country": "المملكة العربية السعودية",
  "watermark_logo": "assets/logo.png",
  "watermark_opacity": 0.30,
  "watermark_og": true
}
```
