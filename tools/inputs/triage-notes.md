# triage notes (idx = index in uniq.json; msg id = last 5 digits)
KEEP (idx: note)
003 sideri vest man tea tray no face -> uniform sideri/card
011 golden dallah row; crop to dallahs (y .62-.92)
012 mabkhara+crystal glasses; crop lower, avoid partial sign letters at left x<.07 y~.72
014 night string lights round tables (event/lights)
016 outdoor table dates+thermos night
019 daqla tea tray no face; crop top 12% (screen text)
020 guest hand taking tea; crop top 20% (guest faces)
021 outdoor table teapots+dates, 2 daqla torsos
024,025 najdi sadu sofa (dim, peeling wall) ; 027 plain grey sofa
028 teapots on dark velvet; crop lower (bin/stanchion bg)
029 gold corner angled: AI remove sign text+emblem (swords/palm); crop flag at right x>.8
030 gold corner close angle: AI remove sign text+emblem
097 gold corner frontal: AI remove sign text + emblem  (HERO rukn)
032 exhibition desserts counter: crop y>.24 (circles on faces); small shirt emblems
043 six teapots calligraphy bases, torsos — excellent
044 pouring tea, masked face: crop y>.36 ; paper cup
055 daqla torso, dallahs, dates tower, water bottles
059 daqla full body masked: crop neck-down (y>.3) fashion
069 dispensers row: crop y>.62 (face circle)
081 daqla+white ghutra dates tray roses — excellent
082 mabkharas+flowers+smoke: crop y>.42 (guest faces)
084 wedding hall chandelier: AI remove 2 tiny flags far end
085 team 14 daqla faces -> needs permission; crop right (Gardenia sign)
086 3 staff faces exhibition counter -> needs permission
093 dallahs+mabkhara+glasses beside purple carpet
095 sideri staff at sweets counter, faces -> needs permission
099 teapots mint/saffron; crop y>.3
101 sweets platter; crop bottom 22% (embossed brand)
103 assorted sweets trays ; 107 sweets gold tray ; 109 pastries platter (معجنات)
117 teapots on gold bases ; 118 karak teapots marble — excellent
121 cappuccino close ; 130 two hostesses chocolate bowl + cappuccino
122 tea tray close ; 129 hostess tea tray ; 127 two hostesses tea + pastries bowl
124 welcome drink close ; 125 welcome tray (crop bottom 28% LEE box) ; 131 red/blue welcome drink ; 134 mint blue welcome drink
128 mojito tray: crop y>.45 ; 126 red+orange juices ; 135 karak glasses ; 136 sahlab cups
140 hostess dallah+finjan stand: crop top 12% (chin) ; 141 hostess tea tray: crop top 6% ; 147 pouring orange infusion: crop top 20% (mask)
144 dallahs with sharaftona cloths
152 sideri full body + Al-Hajri logo: AI remove logo, crop neck-down
160 three electric coffee dispensers najdi panels
166 thobe+mabkhara smoke+dates cart — excellent (teeb)
173 3 masked staff + Ahsa Authority logo: AI remove logo; crop below faces
178 steel heater by pool ; 182 lit heater night: crop x>.3 (man, cans) ; 184 heaters on red carpets
181 sadu majlis garden — excellent ; 183 glass table transparent chairs — excellent
186 aerial blue-carpet majlis: crop x<.78 (man on ladder)
188,189,193 purple carpet + stanchions
EXCLUDE among candidates
002 near-dup of 003 + identifiable bg face; 013 near-dup of 014; 015 clutter boxes, distant guests; 022 identifiable staff faces, scene covered by 021
023 overlay text (covered by 024/025); 035 face circle, covered by 043; 048 paper cups for coffee dominate; 053 masked faces+branded water; 070 paper cups clutter
073 flag + glass glare; 074 masked faces clutter; 092 obstructed foreground, covered by 093; 096 wider dup of 097 with bin; 100 packaging in frame, covered by 101/103
114 + 195(30779) synthetic composite baklava; 116 third-party brand stickers on cups; 120,132,137,139 cappuccino dups (121 kept); 123 dup of 124/125; 133 dup of 122; 138 tattoo arm, redundant
158 dup of 160 + bg person; 177 plain low value
168 skewed; 169 foreign flags+face circle; 170,171 OLD PHONE + old name; 172 WOLFFKRAN logo; 174-176 dups of 173 w/ gov logo; 179,180 tiny low-res; 185 blurry storage; 187 venue name sign + leadership portraits; 190 booths/logos; 191 construction site; 192 designed poster; 194 face circle + pharmacy logos
## added after AI edits (all AI outputs are re-rendered at other sizes -> must composite ONLY the edited region back onto the original via homography + feathered mask)
AI ok: e097,e029,e030 (sign text+emblems gone), e046 (Roshn logo gone; crop y>.25 for face circle; paper cups present), e152 (logo gone; crop neck-down, x<.6), e173 (Ahsa logo gone; crop torso), e155 (Tadawul logo gone; green sideri x2; crop chin-down), e084 (flags gone), e008 (emblem+flag gone; team of 10 masked in hall -> og/hero)
KEEP added: 046, 155, 008
EXCLUDE reasons non-candidates:
000 designed menu poster (has drinks client doesn't serve); 001 kitchen backdrop low value; 004 kitchen counter low value; 005,006 state emblem+flag, covered by 008; 007 cellophane clutter; 009 dup of 008; 010 dup of 011; 017,018 Foot Locker logos; 026 plain sofa dark, 027 kept
031 BCI logo; 033 third-party signage; 034 Al Qaryan logo; 036 face circles+guests; 037,038 face circles + paper cups; 039 brand signs behind; 040 face circle shop; 041 Pickup Burger logo + circle; 042 face circles + guests; 045 identifiable guest face
054 masked faces, glass reflections low value; 056 fire sign, low value; 066 identifiable faces, paper cups, car plates; 080 barcode stickers kitchen; 083 dup of 085; 087 guest faces + circle; 094 messy pile; 105 Darna bakery logo; 148 Marafiq logo + face
047 clutter paper cups guests; 049 Pickup Burger logo; 050 children+guests, old-name sign; 051 old-name sign + staff face, dark; 052 flags + leader screen + sign; 057 tilted, branded water
058 Tom Ford store logos; 060,061 flags + old-name sign + faces (covered by 097); 062 flag-print scarves; 063 wall of portraits; 064,065 Alinma banners; 067,068 SAR logos; 071 Tadawul logos+circles; 072 Caribou logo, tilted
075 retail brand display, paper cup; 076 identifiable face, store; 077 emoji stickers overlay; 078 guests, clutter, packaged snacks
079 guests identifiable incl. woman; 088 face circles; 089 tilted, face circle, posters; 090 guests, flag-emblem drum; 091 big face circle, sign text; 098 dup of 097 with bin; 102 timestamp overlay, jeans legs; 104 stuffed vine leaves - not a client service
106 Darna boxes; 108 plastic wrap; 110-113 synthetic composite backgrounds; 115 designed art (deem logo); 119 designed poster w/ emblem; 142 hostesses skirts/legs - modesty, covered by 129/141; 143 women faces (masked); 145 child + blur; 146 women faces
149 Ajdan logo+flags; 150 SAIL logo+emoji; 151 SAMI logo+flag; 153 Gulf Makers logos+emoji; 154 emoji face + ADES + guest face; 156 logos + circles + flag scarves; 157 SAR logo + emoji; 159 deem brand, paper cups; 161-165 copied infographic (external source); 167 exhibition counter screens, low value
AI mask boxes (fractions l,t,r,b of original): 097 (.385,.10,.615,.43); 029 (.31,.27,.58,.56)+(.79,.33,.93,.60); 030 (.58,.21,1,.57); 152 (.40,.50,.68,.76); 173 (0,.81,1,1); 155 (.03,.60,1,.86); 084 (.44,.385,.68,.465); 046 (.15,.64,.88,1); 008 (.33,.08,.60,.52)
PLAN: prepared/ = AI region composited onto original (SIFT homography, diff mask, feather) -> precrop -> enhance; then tool process with extra manifest columns.
