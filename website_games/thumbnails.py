"""The thumbnail pictures for the website games (used by make_website_games.py).

Each one is a little scene drawn in SVG (a picture made of shapes, 300 x 200). The title goes in a band at the bottom.
To change a thumbnail, edit its scene here and run make_website_games.py again.
"""

SCENES = {}

# ---- IRON VANGUARD: a soldier jumping and firing at a big robot, in a burning city at dusk ----
SCENES["iron-vanguard"] = '''
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c0f1e"/><stop offset="0.55" stop-color="#7a2a24"/><stop offset="1" stop-color="#f0823c"/></linearGradient>
  <radialGradient id="sun" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffe3a0"/><stop offset="1" stop-color="#ffb060" stop-opacity="0"/></radialGradient>
</defs>
<rect width="300" height="200" fill="url(#sky)"/>
<circle cx="225" cy="112" r="46" fill="url(#sun)"/>
<path d="M0 150 V112 h18 v-20 h14 v28 h12 v-38 h20 v30 h16 v-14 h22 v22 h14 v-30 h18 v40 h20 v-24 h16 v16 h24 v-34 h18 v26 h16 v-18 h20 v28 h14 V150 z" fill="#3a1820"/>
<g fill="#ffb347" opacity="0.8"><rect x="24" y="100" width="3" height="4"/><rect x="70" y="96" width="3" height="4"/><rect x="158" y="104" width="3" height="4"/><rect x="200" y="98" width="3" height="4"/><rect x="250" y="110" width="3" height="4"/></g>
<rect y="150" width="300" height="50" fill="#2a1c1c"/>
<rect y="148" width="300" height="5" fill="#5a3a30"/>
<g><path d="M40 150 q4 -18 9 -2 q3 -12 7 0 z" fill="#ff7a2a"/><path d="M44 150 q3 -10 6 0 z" fill="#ffd36a"/></g>
<g transform="translate(212 92)">
  <rect x="-26" y="0" width="52" height="46" rx="8" fill="#5c6470"/><rect x="-26" y="0" width="52" height="46" rx="8" fill="none" stroke="#2a2e36" stroke-width="3"/>
  <rect x="-16" y="-20" width="32" height="22" rx="5" fill="#6c7480"/><rect x="-10" y="-13" width="20" height="6" rx="2" fill="#ff3c3c"/>
  <rect x="-40" y="10" width="16" height="8" rx="3" fill="#4a5058"/><rect x="-54" y="11" width="16" height="5" fill="#2a2e36"/>
  <rect x="-20" y="46" width="12" height="12" fill="#3a3e46"/><rect x="8" y="46" width="12" height="12" fill="#3a3e46"/>
</g>
<g transform="translate(92 98) rotate(-8)">
  <rect x="-9" y="-2" width="18" height="24" rx="4" fill="#3c78dc"/>
  <circle cx="0" cy="-10" r="9" fill="#e8c4a0"/><rect x="-9" y="-19" width="18" height="7" rx="3" fill="#2a4a8a"/>
  <rect x="-3" y="-12" width="10" height="3" fill="#7ad8ff"/>
  <rect x="2" y="4" width="28" height="6" rx="2" fill="#2a2a2e"/>
  <rect x="-8" y="22" width="6" height="12" fill="#22345a" transform="rotate(20 -5 22)"/><rect x="2" y="22" width="6" height="12" fill="#22345a" transform="rotate(-25 5 22)"/>
</g>
<g stroke="#ffe066" stroke-width="3" stroke-linecap="round"><line x1="128" y1="101" x2="142" y2="99"/><line x1="152" y1="98" x2="166" y2="96"/></g>
<circle cx="183" cy="96" r="7" fill="#ffd060"/><circle cx="183" cy="96" r="3" fill="#ffffff"/>
'''

# ---- IRON VANGUARD SIMPLE: blocky soldier, red robots and the purple boss ----
SCENES["iron-vanguard-simple"] = '''
<rect width="300" height="200" fill="#2a2e48"/>
<g fill="#3a3f62"><rect x="10" y="60" width="44" height="100"/><rect x="70" y="40" width="40" height="120"/><rect x="128" y="80" width="50" height="80"/><rect x="196" y="50" width="36" height="110"/></g>
<rect y="152" width="300" height="48" fill="#4a3c30"/>
<rect x="40" y="118" width="20" height="34" fill="#5aaaff"/><rect x="58" y="128" width="14" height="5" fill="#333"/>
<g fill="#ffe65a"><circle cx="84" cy="130" r="3"/><circle cx="102" cy="130" r="3"/><circle cx="120" cy="130" r="3"/></g>
<rect x="138" y="124" width="24" height="28" fill="#dc4a3c"/><rect x="142" y="130" width="6" height="5" fill="#ffe65a"/>
<rect x="210" y="86" width="56" height="66" fill="#a03cc8"/><rect x="216" y="98" width="18" height="8" fill="#ff3c3c"/>
<rect x="200" y="74" width="80" height="7" fill="#222"/><rect x="200" y="74" width="50" height="7" fill="#a03cc8"/>
<circle cx="196" cy="118" r="4" fill="#ff7850"/><circle cx="186" cy="108" r="4" fill="#ff7850"/>
'''

# ---- ROTOR RUMBLE: helicopters fighting over fields, a river and rooftops ----
SCENES["rotor-rumble"] = '''
<rect width="300" height="200" fill="#4a8a4c"/>
<g fill="#57985a"><rect x="0" y="0" width="80" height="80"/><rect x="160" y="0" width="80" height="80"/><rect x="80" y="80" width="80" height="80"/><rect x="240" y="80" width="80" height="80"/></g>
<path d="M-10 150 C60 110 110 175 180 135 S270 110 320 128" fill="none" stroke="#3c78c8" stroke-width="26"/>
<path d="M-10 150 C60 110 110 175 180 135 S270 110 320 128" fill="none" stroke="#5a9adc" stroke-width="14"/>
<rect x="196" y="24" width="56" height="44" fill="#26302a" transform="translate(5 5)"/><rect x="196" y="24" width="56" height="44" fill="#8a8a96"/><rect x="204" y="32" width="40" height="28" fill="none" stroke="#a6a6b2"/>
<g fill="#2e6a34"><circle cx="40" cy="40" r="12"/><circle cx="60" cy="58" r="9"/><circle cx="130" cy="30" r="11"/></g>
<ellipse cx="118" cy="116" rx="26" ry="14" fill="#2c4c2e" opacity="0.6"/>
<g transform="translate(104 98) rotate(-20)">
  <rect x="-48" y="-3" width="34" height="6" fill="#2aa868"/><rect x="-52" y="-10" width="4" height="20" fill="#222"/>
  <path d="M26 0 L8 -14 L-16 -10 L-16 10 L8 14 z" fill="#3ce68c" stroke="#1c7a48" stroke-width="2"/>
  <circle cx="12" cy="0" r="7" fill="#9fd7ff"/>
  <line x1="-36" y1="-30" x2="36" y2="30" stroke="#111" stroke-width="4"/><line x1="-36" y1="30" x2="36" y2="-30" stroke="#111" stroke-width="4"/>
</g>
<g transform="translate(228 132) rotate(160)">
  <rect x="-44" y="-3" width="30" height="6" fill="#b03c34"/>
  <path d="M24 0 L8 -13 L-14 -9 L-14 9 L8 13 z" fill="#e6504a" stroke="#8a2420" stroke-width="2"/>
  <line x1="-32" y1="-28" x2="32" y2="28" stroke="#111" stroke-width="4"/><line x1="-32" y1="28" x2="32" y2="-28" stroke="#111" stroke-width="4"/>
</g>
<g stroke="#3ce68c" stroke-width="3"><line x1="134" y1="88" x2="150" y2="94"/><line x1="160" y1="98" x2="176" y2="104"/></g>
<circle cx="200" cy="114" r="10" fill="#ffb040"/><circle cx="200" cy="114" r="5" fill="#fff0b0"/>
<g fill="#c8fff0"><circle cx="60" cy="150" r="5"/><circle cx="74" cy="160" r="4"/></g>
'''

# ---- BLOCK CRAWLER: a dungeon room, the hero, monsters, a chest and a crowned boss ----
SCENES["block-crawler"] = '''
<rect width="300" height="200" fill="#56545e"/>
<g stroke="#4a4852" stroke-width="1">
  <path d="M0 40 H300 M0 80 H300 M0 120 H300 M0 160 H300 M40 0 V200 M80 0 V200 M120 0 V200 M160 0 V200 M200 0 V200 M240 0 V200 M280 0 V200"/>
</g>
<rect width="300" height="30" fill="#7c798a"/><rect y="24" width="300" height="10" fill="#48465a"/>
<rect x="130" y="0" width="40" height="34" fill="#28a050"/><g fill="#c8ffdc"><rect x="136" y="6" width="28" height="3"/><rect x="136" y="14" width="28" height="3"/><rect x="136" y="22" width="28" height="3"/></g>
<rect x="60" y="88" width="40" height="40" fill="#7c798a"/><rect x="60" y="120" width="40" height="8" fill="#48465a"/>
<g transform="translate(214 90) scale(2.1)">
  <ellipse cx="0" cy="9" rx="12" ry="4" fill="#3a3842"/>
  <rect x="-7" y="4" width="6" height="10" fill="#5a5248"/><rect x="1" y="4" width="6" height="10" fill="#5a5248"/>
  <rect x="-8" y="-10" width="16" height="16" fill="#78706a"/><rect x="-7" y="-24" width="14" height="14" fill="#968c80"/>
  <rect x="-5" y="-19" width="3" height="3" fill="#ff7828"/><rect x="2" y="-19" width="3" height="3" fill="#ff7828"/>
  <path d="M-8 -24 v-6 l4 3 l4 -5 l4 5 l4 -3 v6 z" fill="#f0d246"/>
</g>
<g transform="translate(110 150)">
  <ellipse cx="0" cy="9" rx="13" ry="5" fill="#3a3842"/>
  <rect x="-7" y="4" width="6" height="10" fill="#32385a"/><rect x="1" y="4" width="6" height="10" fill="#32385a"/>
  <rect x="-8" y="-10" width="16" height="16" fill="#3c78dc"/><rect x="-7" y="-24" width="14" height="14" fill="#ebc8aa"/>
  <rect x="-8" y="-28" width="16" height="6" fill="#969aaa"/>
  <line x1="10" y1="-6" x2="34" y2="-22" stroke="#e0e4f0" stroke-width="4"/><line x1="10" y1="-6" x2="5" y2="-3" stroke="#6e5032" stroke-width="4"/>
</g>
<path d="M118 112 A40 40 0 0 1 166 110" fill="none" stroke="#ffffff" stroke-width="5" opacity="0.5"/>
<g transform="translate(160 132)"><rect x="-7" y="-10" width="16" height="16" fill="#3c64a0"/><rect x="-6" y="-24" width="14" height="14" fill="#5aa05a"/><rect x="-4" y="-19" width="3" height="3" fill="#143214"/><rect x="3" y="-19" width="3" height="3" fill="#143214"/></g>
<g transform="translate(40 166)"><rect x="-14" y="-10" width="28" height="20" fill="#785028"/><rect x="-14" y="-10" width="28" height="8" fill="#966434"/><rect x="-3" y="-5" width="6" height="7" fill="#f0d246"/></g>
<g fill="#3ce682"><path d="M262 170 l6 8 l-6 8 l-6 -8 z"/><path d="M280 160 l5 7 l-5 7 l-5 -7 z"/></g>
'''

# ---- CHESS: a corner of the board with a classic king and a robot queen facing off ----
SCENES["chess"] = '''
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a2c36"/><stop offset="1" stop-color="#16171e"/></linearGradient></defs>
<rect width="300" height="200" fill="url(#bg)"/>
<g transform="translate(30 30) skewX(-12)">
  <g fill="#f0d9b5"><rect x="0" y="0" width="34" height="34"/><rect x="68" y="0" width="34" height="34"/><rect x="136" y="0" width="34" height="34"/><rect x="34" y="34" width="34" height="34"/><rect x="102" y="34" width="34" height="34"/><rect x="170" y="34" width="34" height="34"/><rect x="0" y="68" width="34" height="34"/><rect x="68" y="68" width="34" height="34"/><rect x="136" y="68" width="34" height="34"/><rect x="34" y="102" width="34" height="34"/><rect x="102" y="102" width="34" height="34"/><rect x="170" y="102" width="34" height="34"/></g>
  <g fill="#b58863"><rect x="34" y="0" width="34" height="34"/><rect x="102" y="0" width="34" height="34"/><rect x="170" y="0" width="34" height="34"/><rect x="0" y="34" width="34" height="34"/><rect x="68" y="34" width="34" height="34"/><rect x="136" y="34" width="34" height="34"/><rect x="34" y="68" width="34" height="34"/><rect x="102" y="68" width="34" height="34"/><rect x="170" y="68" width="34" height="34"/><rect x="0" y="102" width="34" height="34"/><rect x="68" y="102" width="34" height="34"/><rect x="136" y="102" width="34" height="34"/></g>
</g>
<g transform="translate(96 46)">
  <path d="M-22 92 h44 l-3 -10 h-38 z" fill="#faf6ec" stroke="#342c26" stroke-width="2"/>
  <path d="M-14 82 l3 -30 h22 l3 30 z" fill="#faf6ec" stroke="#342c26" stroke-width="2"/>
  <ellipse cx="0" cy="50" rx="20" ry="7" fill="#faf6ec" stroke="#342c26" stroke-width="2"/>
  <path d="M-4 18 h8 v8 h8 v8 h-8 v10 h-8 v-10 h-8 v-8 h8 z" fill="#faf6ec" stroke="#342c26" stroke-width="2"/>
</g>
<g transform="translate(204 50)">
  <rect x="-24" y="76" width="48" height="12" rx="3" fill="#464a56" stroke="#101016" stroke-width="2"/>
  <rect x="-16" y="40" width="32" height="38" rx="5" fill="#464a56" stroke="#101016" stroke-width="2"/>
  <rect x="-18" y="16" width="36" height="26" rx="5" fill="#464a56" stroke="#101016" stroke-width="2"/>
  <circle cx="-8" cy="28" r="4" fill="#ff463c"/><circle cx="8" cy="28" r="4" fill="#ff463c"/>
  <path d="M-16 16 l3 -12 l4 12 M-3 16 l3 -14 l3 14 M10 16 l4 -12 l3 12" fill="#ff463c"/>
</g>
<path d="M130 70 q30 -30 50 0" fill="none" stroke="#ffd66e" stroke-width="3" stroke-dasharray="5 4"/>
<path d="M176 64 l6 6 l-9 2 z" fill="#ffd66e"/>
'''

# ---- COOKIE BAKERY TYCOON: a giant cookie, a golden cookie, crumbs and floating +1s ----
SCENES["cookie-bakery-tycoon"] = '''
<defs><radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffe9a8"/><stop offset="1" stop-color="#f1e0c3" stop-opacity="0"/></radialGradient></defs>
<rect width="300" height="200" fill="#f1e0c3"/>
<g stroke="#e9d6b4" stroke-width="2"><path d="M0 20 H300 M0 44 H300 M0 68 H300 M0 92 H300 M0 116 H300 M0 140 H300"/></g>
<circle cx="120" cy="82" r="70" fill="url(#glow)"/>
<circle cx="120" cy="82" r="56" fill="#c48c50"/><circle cx="120" cy="82" r="56" fill="none" stroke="#96643a" stroke-width="5"/>
<g fill="#5a371a"><circle cx="96" cy="62" r="7"/><circle cx="130" cy="56" r="6"/><circle cx="148" cy="80" r="7"/><circle cx="104" cy="96" r="6"/><circle cx="128" cy="108" r="7"/><circle cx="88" cy="80" r="4"/><circle cx="150" cy="104" r="4"/></g>
<g fill="#78502a"><circle cx="190" cy="70" r="3"/><circle cx="196" cy="94" r="2"/><circle cx="60" cy="120" r="3"/></g>
<g font-family="Georgia, serif" font-weight="bold" fill="#8a5a30"><text x="182" y="54" font-size="16">+1</text><text x="58" y="40" font-size="13">+1</text><text x="200" y="120" font-size="14">+5</text></g>
<circle cx="248" cy="52" r="24" fill="#ffd250" opacity="0.4"/><circle cx="248" cy="52" r="16" fill="#ffd750"/><circle cx="248" cy="52" r="16" fill="none" stroke="#c8961e" stroke-width="3"/>
<g fill="#82501a"><circle cx="243" cy="47" r="2"/><circle cx="252" cy="55" r="2"/></g>
<rect x="230" y="92" width="56" height="44" rx="6" fill="#fffae8" stroke="#e1af3c" stroke-width="2"/>
<rect x="238" y="100" width="40" height="6" rx="2" fill="#5a3c23"/><rect x="238" y="112" width="26" height="4" rx="2" fill="#a07850"/><rect x="238" y="122" width="34" height="4" rx="2" fill="#a07850"/>
'''

# ---- SPACE BAR SMASH: a glowing space bar being smashed, with sparks and flames ----
SCENES["space-bar-smash"] = '''
<rect width="300" height="200" fill="#19162a"/>
<g stroke-linecap="round" stroke-width="4">
  <line x1="150" y1="78" x2="150" y2="30" stroke="#ffcd46"/><line x1="110" y1="84" x2="80" y2="40" stroke="#5ad282"/><line x1="190" y1="84" x2="222" y2="40" stroke="#5a8ce6"/>
  <line x1="88" y1="104" x2="40" y2="84" stroke="#e6504a"/><line x1="212" y1="104" x2="262" y2="84" stroke="#ffffff"/>
</g>
<g fill="#ffcd46"><circle cx="58" cy="56" r="4"/><circle cx="244" cy="56" r="4"/><circle cx="150" cy="20" r="3"/></g>
<rect x="60" y="96" width="180" height="40" rx="10" fill="#3a3652"/>
<rect x="64" y="92" width="172" height="38" rx="9" fill="#ffcd46"/>
<text x="150" y="118" font-family="Arial" font-size="18" font-weight="bold" text-anchor="middle" fill="#19162a">SPACE</text>
<text x="150" y="70" font-family="Arial Black, Arial" font-size="22" font-weight="bold" text-anchor="middle" fill="#ff8228" transform="rotate(-4 150 70)">ON FIRE!</text>
<g><path d="M30 160 q6 -26 12 0 z M70 160 q8 -34 16 0 z M120 160 q6 -22 12 0 z M170 160 q8 -30 16 0 z M220 160 q6 -26 12 0 z M260 160 q7 -32 14 0 z" fill="#ff5014"/>
<path d="M33 160 q3 -12 6 0 z M74 160 q4 -16 8 0 z M123 160 q3 -10 6 0 z M174 160 q4 -14 8 0 z M223 160 q3 -12 6 0 z M263 160 q4 -14 8 0 z" fill="#ffd060"/></g>
'''

# ---- PONG: paddles, the ball with a motion trail, the dashed middle line and the score ----
SCENES["pong"] = '''
<rect width="300" height="200" fill="#000"/>
<line x1="150" y1="8" x2="150" y2="162" stroke="#5a5a64" stroke-width="4" stroke-dasharray="10 10"/>
<g font-family="Arial" font-weight="bold" font-size="36" fill="#fff" text-anchor="middle"><text x="96" y="50">3</text><text x="204" y="50">5</text></g>
<rect x="22" y="70" width="9" height="50" fill="#fff"/><rect x="269" y="96" width="9" height="50" fill="#fff"/>
<g fill="#fff"><circle cx="186" cy="104" r="8"/><circle cx="170" cy="98" r="6" opacity="0.5"/><circle cx="156" cy="93" r="5" opacity="0.3"/><circle cx="143" cy="88" r="4" opacity="0.15"/></g>
'''

# ---- DVD BOUNCE: the logo heading for the corner, with a dotted path and CORNER! ----
SCENES["dvd-bounce"] = '''
<rect width="300" height="200" fill="#000"/>
<path d="M30 130 L110 60 L170 112 L238 50" fill="none" stroke="#444" stroke-width="2" stroke-dasharray="4 6"/>
<g transform="translate(188 22) skewX(-10)">
  <text x="44" y="38" font-family="Arial Black, Arial" font-size="34" font-weight="bold" text-anchor="middle" fill="#ff9d28">DVD</text>
  <ellipse cx="44" cy="50" rx="42" ry="9" fill="#ff9d28"/>
  <text x="44" y="54" font-family="Arial" font-size="9" font-weight="bold" text-anchor="middle" fill="#000">VIDEO</text>
</g>
<g fill="#ff4a4a"><rect x="270" y="20" width="5" height="5"/><rect x="252" y="66" width="5" height="5" fill="#5ac8ff"/><rect x="284" y="52" width="4" height="4" fill="#ffe65a"/><rect x="262" y="34" width="4" height="4" fill="#8aff8a"/></g>
<text x="96" y="140" font-family="Arial Black, Arial" font-size="26" font-weight="bold" text-anchor="middle" fill="#ff5ad2" transform="rotate(-6 96 140)">CORNER!</text>
'''


# ---- IRON VANGUARD: HALLOWEEN: a witch-hat soldier fighting King Jack-o'-Lantern under the moon ----
SCENES["iron-vanguard-halloween"] = '''
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#12081e"/><stop offset="1" stop-color="#6e3240"/></linearGradient></defs>
<rect width="300" height="200" fill="url(#sky)"/>
<circle cx="240" cy="42" r="26" fill="#faf5dc"/><circle cx="252" cy="36" r="22" fill="#1a0c22"/>
<g fill="#28141e"><path d="M10 50 l14 6 l-6 -10 z"/><path d="M60 30 l12 5 l-5 -8 z"/></g>
<g fill="#3c3c46"><rect x="20" y="130" width="16" height="30"/><circle cx="28" cy="130" r="8"/><rect x="250" y="134" width="14" height="26"/><circle cx="257" cy="134" r="7"/></g>
<rect y="158" width="300" height="42" fill="#34261c"/><rect y="156" width="300" height="5" fill="#5a3c22"/>
<g fill="#e6781e"><ellipse cx="58" cy="152" rx="13" ry="10"/><ellipse cx="228" cy="152" rx="11" ry="9"/></g>
<g transform="translate(196 86)">
  <rect x="-7" y="30" width="14" height="44" fill="#285a28"/>
  <ellipse cx="0" cy="0" rx="44" ry="34" fill="#ff8220"/>
  <path d="M-15 -34 A15 34 0 0 0 -15 34 M15 -34 A15 34 0 0 1 15 34" fill="none" stroke="#c85a0a" stroke-width="3"/>
  <path d="M-26 -8 h14 l-7 -12 z M12 -8 h14 l-7 -12 z" fill="#ffe65a"/>
  <path d="M-28 10 h56 l-10 9 l-9 -7 l-9 7 l-9 -7 l-9 7 z" fill="#ffe65a"/>
  <path d="M-20 -32 v-14 l10 8 l10 -12 l10 12 l10 -8 v14 z" fill="#ffd23c"/>
</g>
<g transform="translate(86 124)">
  <rect x="-8" y="0" width="7" height="22" fill="#282838"/><rect x="2" y="0" width="7" height="22" fill="#282838"/>
  <rect x="-11" y="-24" width="22" height="26" rx="5" fill="#468cff"/>
  <circle cx="0" cy="-32" r="9" fill="#ebc8aa"/>
  <path d="M-14 -38 h28 l-12 -26 z" fill="#28143c"/><rect x="-10" y="-41" width="20" height="4" fill="#ff8c28"/>
  <rect x="2" y="-16" width="30" height="6" rx="2" fill="#ff46e6"/>
</g>
<g stroke="#ff46e6" stroke-width="4" stroke-linecap="round"><line x1="124" y1="111" x2="140" y2="109"/></g>
<circle cx="150" cy="108" r="6" fill="#ffffff"/>
'''

# ---- IRON VANGUARD: CHRISTMAS: a Santa-hat soldier fighting the Snow Golem in a snowy village ----
SCENES["iron-vanguard-christmas"] = '''
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e1432"/><stop offset="1" stop-color="#465a8c"/></linearGradient></defs>
<rect width="300" height="200" fill="url(#sky)"/>
<circle cx="246" cy="40" r="22" fill="#faf5dc"/>
<g fill="#5a3228"><rect x="6" y="112" width="44" height="46"/><rect x="250" y="118" width="40" height="40"/></g>
<g fill="#ffffff"><path d="M0 112 h56 l-28 -26 z"/><path d="M244 118 h52 l-26 -24 z"/></g>
<g><circle cx="12" cy="114" r="2.5" fill="#ff3c3c"/><circle cx="22" cy="114" r="2.5" fill="#3cdc5a"/><circle cx="32" cy="114" r="2.5" fill="#ffdc3c"/><circle cx="42" cy="114" r="2.5" fill="#50a0ff"/></g>
<rect x="20" y="126" width="14" height="12" fill="#ffdc78"/>
<rect y="158" width="300" height="42" fill="#d2dcea"/><rect y="156" width="300" height="6" fill="#ffffff"/>
<g transform="translate(200 158)">
  <circle cx="0" cy="-22" r="26" fill="#f0f6ff"/><circle cx="0" cy="-62" r="19" fill="#f0f6ff"/><circle cx="0" cy="-92" r="14" fill="#f0f6ff"/>
  <path d="M-18 -66 l-30 -14 l26 2 z M18 -66 l30 -14 l-26 2 z" fill="#a0d2f0"/>
  <path d="M0 -92 l-18 3 l18 5 z" fill="#ff8c28"/>
  <circle cx="-5" cy="-97" r="3" fill="#c81e1e"/><circle cx="5" cy="-97" r="3" fill="#c81e1e"/>
  <rect x="-13" y="-122" width="26" height="18" fill="#19191e"/><rect x="-19" y="-106" width="38" height="5" fill="#19191e"/><rect x="-13" y="-109" width="26" height="4" fill="#c81e1e"/>
</g>
<g transform="translate(90 134)">
  <rect x="-8" y="0" width="7" height="22" fill="#282838"/><rect x="2" y="0" width="7" height="22" fill="#282838"/>
  <rect x="-11" y="-24" width="22" height="26" rx="5" fill="#468cff"/>
  <circle cx="0" cy="-32" r="9" fill="#ebc8aa"/>
  <path d="M-11 -38 h22 l-24 -14 z" fill="#dc2828"/><rect x="-11" y="-41" width="22" height="5" rx="2" fill="#ffffff"/><circle cx="-13" cy="-52" r="4" fill="#ffffff"/>
  <rect x="2" y="-16" width="30" height="6" rx="2" fill="#3c3c40"/>
</g>
<g fill="#ffffff"><circle cx="134" cy="120" r="5"/><circle cx="150" cy="116" r="5"/></g>
<g fill="#ffffff" opacity="0.9"><circle cx="40" cy="30" r="2"/><circle cx="90" cy="60" r="2"/><circle cx="140" cy="24" r="2"/><circle cx="180" cy="70" r="2"/><circle cx="120" cy="90" r="1.5"/><circle cx="70" cy="96" r="1.5"/></g>
'''


def thumbnail_svg(game_id, title, band_color, text_color):
    """The finished 1280x720 (16:9) SVG for one game: its scene, plus its title on a band along the bottom."""
    scene = SCENES[game_id]
    title = title.replace("&", "&amp;")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720" role="img" aria-labelledby="t">
  <title id="t">{title} - game thumbnail</title>
  <clipPath id="bounds"><rect width="1280" height="720"/></clipPath>
  <g clip-path="url(#bounds)">
    <g transform="scale(4.266667)">
{scene}
    </g>
    <rect y="588" width="1280" height="132" fill="{band_color}" opacity="0.93"/>
    <text x="640" y="672" font-family="Arial, Helvetica, sans-serif" font-size="68" font-weight="bold" text-anchor="middle" fill="{text_color}">{title}</text>
  </g>
</svg>
'''
