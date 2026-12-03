# zoom-check findings (round 3) — written as I look
- 067 booth-entrance (30835): map labels readable (Riyadh, Dammam...) -> NOT clean. fix/exclude.
- 031 exhibition-booth (30791): chocolates carry green logo, lanyard strip, wavy brand lines -> NOT clean.
- 097/029/030 corner: old-name sign + emblems gone on centre panel (checked cf1, ca1, cd1). BUT small swords-and-palm emblem engraved on 2-3 mabkharas on the shelves, recognisable at 800% -> remove (classical inpaint, tiny).
- 030 dallah-closeup: stack of patterned paper cups beside dallah (decorative motif, no logo) — already noted in catalog.
- 008 team hall: emblem gone in alcove BUT flag bottom (green with white script) still visible between heads at x~.33-.36,y~.50-.56 and sword handles/crossing between heads at x~.46-.54,y~.48-.56 -> NOT clean.
- 017 retail stand (30765): shirt logo gone; BUT red sale banner with Arabic text 'أسعار' in background right + green football shirts + hang tag; store interior. readable promo text -> crop right side or fix.
- 034 sweets-platters (30794): wall/counter logo gone; BUT left circles with words 'Mastry','Integrity' + right text boxes + lanyard with logo strip + chocolate labels (illegible) + factory aerial on screen -> NOT clean.
- 063 buffet (30830): wall clean, heads original. small stacks of patterned paper cups on table (no logo); box under date palm has tiny illegible gold mark; fine. note paper cups in catalog.
- 065 welcome table (30832): pink sign blank, wrappers illegible; thin purple banner strip at right edge -> tighten crop.
- 105 pistachio: lid clean; box side walls have faint tone-on-tone pattern/lettering (dark red on red) at left/right edges -> crop tighter.
- 084 wedding hall: flags gone, wall clean at 400%; guests distant. OK.
- 152 black-gold sideri: counter clean, no logo anywhere at 300%. OK.
- 155 green sideri (31734): counter clean; BUT wall behind is the organisation's chevron brand pattern; wrappers gold mark illegible. -> fix wall (AI, heads kept) or re-status.
- corner counters/trays (cf2, cf3, ca2): no text. OK apart from mabkhara emblems.
DECISIONS: 031 -> exclude (branding on wall, every chocolate, lanyard, + paper cups: cannot be region-only). 017 -> exclude (retail store with readable promo sign/merchandise, weak). 067, 034, 155 -> one retry edit each. 008 -> extend composite between heads using existing AI output. 097/029/030 -> inpaint tiny mabkhara emblems. 065, 105 -> tighter crop.
COORDS (fractions of original): 097 mabkhara emblems [.274,.155,.295,.183],[.705,.157,.726,.185]; 029 [.176,.293,.197,.318],[.640,.343,.657,.362]; 030 two mabkharas near x .39-.41/.47-.49, y .268-.287 (verify).
067: existing AI output already has clean map -> widen composite box to [.44,.37,1,.60] + keep head ellipses (.455,.565,.055,.05),(.63,.57,.055,.05),(.70,.59,.03,.025). no new AI call.
008: widen box to [.30,.08,.62,.565] + keep ellipses heads x=.342,.395,.442,.495,.55,.605 y~.535-.555 rx .02 ry .035. no new AI call.
034: crop only [.16,.30,.85,.78] (drops icon circles, text boxes, screen watermark). check lanyard.
155: wall chevrons = brand pattern -> ONE new AI edit (plain navy wall), heads kept by ellipses.
065: precrop [0,0,.685,1]. 105: precrop [.055,0,.89,1].
031, 017 -> exclude.
AFTER FIX (looked zoomed): 097 mabkhara emblems gone (q1,q2). 030 gone (k1). 029 left gone, right one = illegible smudge at 600% (k2). 008 flag+sword remnants gone (p008_v4), heads original. 067 map labels gone, lanyards illegible, cropped left bystanders (p067_v2). 155 wall plain (p155_v3). 065/105 tighter crop.
034: after cropping out the org's value circles + text boxes only 497x614 remains (<480 web width after slot crop) -> EXCLUDE (too small once cleaned).
