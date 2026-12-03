# round 4 layout: which pixels each kept photo uses. No crop ever hides a head or a logo; crops only trim floor/empty bands/edge clutter and fit the row shape.
SHAPES={"P":(3,4,900,1200),"L":(4,3,1200,900),"W":(16,9,1280,720),"T":(9,16,720,1280),"S":(1,1,1000,1000)}
# AI-sharpened sources allowed ONLY for photos with no person at all (owner rule 14446765)
AI_ENH=[12,14,25,27,28,29,30,93,96,97,100,101,103,105,106,107,109,118,121,144,160,167,177,178,181,183,184,189,193]
DROP_DUP={54:"مكرر (لقطة أوسع لنفس مشهد 30818)"}
# overlays typed on top of the picture: how each is removed
OVERLAY={23:dict(kind="ai",ai="o023.png",boxes=[[.28,.47,.72,.64]]),   # جلسة بلا أي شخص
 # ختم التاريخ: إزالة كلاسيكية بحتة (قناع الحروف + تعبئة خطية من البكسلات المجاورة) — بلا أي ذكاء اصطناعي
 31:dict(kind="classic",boxes=[[.66,.918,.955,.962]]),34:dict(kind="classic",boxes=[[.62,.938,.965,.982]]),
 169:dict(kind="textmask",boxes=[[.66,.918,1,.965]]),
 # رقم واسم قديمان مكتوبان فوق الصورة ويمرّان فوق الملابس: الإزالة الكلاسيكية تترك لطخاً ظاهرة، فيؤخذ من النسخة المعدّلة ما تحت حروف الكتابة فقط
 # (قناع الحروف)، والوجوه مستثناة بقطع ناقص؛ كل بكسل خارج الحروف من الأصل.
 170:dict(kind="strokes",ai="o170.png",boxes=[[.26,.325,.88,.505]],keep=[[.34,.30,.07,.065]]),
 171:dict(kind="strokes",ai="o171.png",boxes=[[.2,.485,.82,.685]],classic=[[.6,.93,.935,.985]])}
# explicit shape/anchor overrides: id -> (shape, fx, fy)  (fx,fy = centre of crop window as fraction; None = auto)
OVR={}
