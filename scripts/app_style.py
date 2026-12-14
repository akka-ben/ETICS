"""Projet ETICS - habillage de l'application : couleurs de la police, illustrations SVG originales, CSS.
Aucune image externe ni emoji : tout est dessine ici (insigne, gyrophare, salle d'interrogatoire, ruban, scelles)."""

NAVY, BLUE, BLUE2, RED, GOLD, TAPE, PAPER = "#0A1A33", "#1D4ED8", "#0F3B8C", "#DC2626", "#C9A227", "#F5C400", "#F7F3EA"
VERDICT_COULEUR = {"bon": "#15803D", "mauvais": "#B45309", "toxique": RED}
GRAVITE_COULEUR = {1: "#64748B", 2: "#D97706", 3: RED}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600&family=Courier+Prime:wght@400;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText {{ font-family: 'Inter', system-ui, sans-serif; }}
h1, h2, h3, .etics-titre {{ font-family: 'Oswald', 'Arial Narrow', sans-serif !important; letter-spacing: .02em; }}
.block-container {{ padding-top: 1.2rem; max-width: 1280px; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* ---------- bandeau ---------- */
.etics-hero {{ position: relative; border-radius: 16px; overflow: hidden; color: #fff;
  background: radial-gradient(circle at 85% 20%, #1E3A8A 0%, {NAVY} 55%, #050B18 100%);
  padding: 26px 30px 22px 30px; box-shadow: 0 10px 30px rgba(10,26,51,.35); }}
.etics-hero .barre {{ position:absolute; top:0; left:0; right:0; height:7px; display:flex; }}
.etics-hero .barre span {{ flex:1; }}
.etics-hero .barre .r {{ background:{RED}; animation: gyro 1.2s infinite; }}
.etics-hero .barre .b {{ background:#2563EB; animation: gyro 1.2s infinite .6s; }}
@keyframes gyro {{ 0%,100% {{ opacity:1; box-shadow:0 0 18px 4px currentColor; }} 50% {{ opacity:.25; box-shadow:none; }} }}
.etics-hero .ligne {{ display:flex; gap:24px; align-items:center; flex-wrap:wrap; }}
.etics-hero .ligne > div:nth-child(2) {{ flex:1; min-width:260px; }}
@media (max-width: 1150px) {{ .etics-hero .illu {{ display:none; }} .etics-hero h1 {{ font-size:1.8rem; }} }}
.etics-hero h1 {{ color:#fff; margin:0; font-size:2.35rem; line-height:1.1; }}
.etics-hero .sous {{ color:#C7D2FE; font-size:1rem; margin-top:6px; }}
.etics-hero .chips {{ margin-top:12px; display:flex; gap:8px; flex-wrap:wrap; }}
.etics-hero .chip {{ border:1px solid rgba(255,255,255,.25); border-radius:999px; padding:3px 12px; font-size:.78rem;
  color:#E0E7FF; background:rgba(255,255,255,.06); }}
.etics-hero .illu {{ margin-left:auto; opacity:.95; }}

/* ---------- ruban de scene ---------- */
.etics-ruban {{ margin:14px 0 6px 0; height:30px; overflow:hidden; border-radius:4px; transform: rotate(-0.4deg);
  background: repeating-linear-gradient(-45deg, {TAPE} 0 22px, #111 22px 44px); box-shadow:0 3px 8px rgba(0,0,0,.25); }}
.etics-ruban div {{ background:{TAPE}; width:max-content; margin:4px auto 0 auto; padding:1px 18px; font-family:'Oswald',sans-serif;
  font-weight:700; letter-spacing:.25em; font-size:.85rem; color:#111; white-space:nowrap; }}

/* ---------- onglets ---------- */
.stTabs [data-baseweb="tab-list"] {{ gap:6px; }}
.stTabs [data-baseweb="tab"] {{ background:#E4E9F2; border-radius:10px 10px 0 0; padding:10px 18px; font-family:'Oswald',sans-serif;
  letter-spacing:.06em; text-transform:uppercase; font-size:.95rem; }}
.stTabs [aria-selected="true"] {{ background:{NAVY} !important; color:#fff !important; }}

/* ---------- cartes ---------- */
.carte {{ background:#fff; border-radius:14px; padding:18px 20px; box-shadow:0 2px 10px rgba(15,23,42,.08); border:1px solid #E2E8F0; }}
.carte h4 {{ font-family:'Oswald',sans-serif; margin:0 0 6px 0; color:{NAVY}; letter-spacing:.04em; text-transform:uppercase; font-size:1rem; }}
.etape {{ display:flex; gap:12px; align-items:flex-start; padding:10px 0; border-bottom:1px dashed #CBD5E1; }}
.etape .num {{ background:{NAVY}; color:{GOLD}; font-family:'Oswald'; border-radius:8px; min-width:34px; height:34px;
  display:flex; align-items:center; justify-content:center; font-weight:700; }}

/* ---------- dossier et tampon ---------- */
.dossier {{ position:relative; background:{PAPER}; border-radius:4px 14px 14px 14px; padding:22px 26px 18px 26px;
  box-shadow: 0 8px 24px rgba(15,23,42,.18); border:1px solid #E7DCC3; margin-top:18px;
  background-image: repeating-linear-gradient(0deg, transparent 0 27px, rgba(29,78,216,.06) 27px 28px); }}
.dossier:before {{ content: attr(data-onglet); position:absolute; top:-26px; left:0; background:#E9DFC6; border:1px solid #E7DCC3;
  border-bottom:none; border-radius:8px 8px 0 0; padding:3px 16px; font-family:'Oswald'; letter-spacing:.12em; font-size:.8rem; color:#5B4A23; }}
.tampon {{ display:inline-block; transform: rotate(-7deg); border:5px double currentColor; border-radius:10px; padding:6px 22px;
  font-family:'Oswald',sans-serif; font-weight:700; font-size:2.6rem; letter-spacing:.18em; opacity:.88;
  mix-blend-mode:multiply; animation: tamponne .45s cubic-bezier(.2,1.6,.4,1) both; }}
@keyframes tamponne {{ 0% {{ transform: rotate(-7deg) scale(2.2); opacity:0; }} 100% {{ transform: rotate(-7deg) scale(1); opacity:.88; }} }}
.tampon small {{ display:block; font-size:.72rem; letter-spacing:.2em; text-align:center; margin-top:-4px; }}
.etiquettes {{ display:flex; gap:12px; flex-wrap:wrap; margin-top:14px; }}
.etiquette {{ position:relative; background:#fff; border:1px solid #D6CBB0; border-radius:6px 6px 6px 18px; padding:8px 14px 8px 26px;
  min-width:150px; box-shadow:0 2px 4px rgba(0,0,0,.08); }}
.etiquette:before {{ content:''; position:absolute; left:9px; top:50%; width:8px; height:8px; margin-top:-4px; border-radius:50%;
  background:{PAPER}; border:2px solid #A8956A; }}
.etiquette b {{ display:block; font-family:'Oswald'; font-size:1.55rem; color:{NAVY}; line-height:1.1; }}
.etiquette span {{ font-size:.75rem; color:#6B5B36; text-transform:uppercase; letter-spacing:.08em; }}
.jauge {{ display:flex; gap:4px; margin-top:6px; }}
.jauge i {{ flex:1; height:12px; border-radius:3px; background:#E5E7EB; }}

/* ---------- scelles (tactiques) ---------- */
.scelle {{ position:relative; background:#fff; border-radius:10px; padding:12px 16px 12px 18px; margin:10px 0;
  border:1px solid #E2E8F0; box-shadow:0 2px 6px rgba(15,23,42,.06); }}
.scelle .bande {{ position:absolute; left:0; top:0; bottom:0; width:6px; border-radius:10px 0 0 10px; }}
.scelle .tete {{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; font-size:.8rem; color:#475569; }}
.pastille {{ border-radius:999px; padding:2px 10px; font-weight:600; color:#fff; font-size:.75rem; letter-spacing:.03em; }}
.scelle .cit {{ font-family:'Courier Prime',monospace; font-size:1.02rem; color:#0B1730; margin:6px 0 4px 0; }}
.scelle .just {{ font-size:.88rem; color:#334155; }}
.scelle .num {{ margin-left:auto; font-family:'Oswald'; color:#94A3B8; letter-spacing:.1em; }}

/* ---------- transcription ---------- */
.transcript {{ background:#0B1220; border-radius:14px; padding:16px; max-height:560px; overflow-y:auto;
  box-shadow: inset 0 0 0 1px #1E293B; }}
.bulle {{ max-width:78%; margin:8px 0; padding:9px 13px; border-radius:12px; font-size:.92rem; line-height:1.4; position:relative; }}
.bulle .qui {{ font-family:'Oswald'; letter-spacing:.06em; font-size:.72rem; text-transform:uppercase; opacity:.8; margin-bottom:2px; }}
.bulle.enq {{ background:#1E3A8A; color:#E0E7FF; border-top-left-radius:2px; }}
.bulle.int {{ background:#E2E8F0; color:#0F172A; margin-left:auto; border-top-right-radius:2px; }}
.bulle.aut {{ background:#334155; color:#E2E8F0; margin-left:auto; margin-right:auto; }}
.bulle.alerte {{ outline:3px solid {RED}; box-shadow:0 0 16px rgba(220,38,38,.55); }}
.bulle .tag {{ display:inline-block; margin-top:6px; background:{RED}; color:#fff; border-radius:6px; padding:1px 8px; font-size:.72rem; }}
.bulle .detox {{ height:3px; border-radius:2px; background:rgba(255,255,255,.18); margin-top:6px; }}
.bulle .detox i {{ display:block; height:3px; border-radius:2px; background:{TAPE}; }}
.coupure {{ text-align:center; color:#64748B; font-size:.75rem; letter-spacing:.3em; margin:6px 0; }}

/* ---------- vide ---------- */
.vide {{ text-align:center; padding:10px 0 0 0; color:#475569; }}
.vide h3 {{ color:{NAVY}; margin-bottom:2px; }}
div[data-testid="stMetricValue"] {{ font-family:'Oswald'; color:{NAVY}; }}
.stButton>button[kind="primary"] {{ background:{RED}; border-color:{RED}; font-family:'Oswald'; letter-spacing:.12em;
  text-transform:uppercase; padding:.55rem 1.6rem; }}
.stButton>button[kind="primary"]:hover {{ background:#B91C1C; border-color:#B91C1C; }}
.pied {{ text-align:center; color:#94A3B8; font-size:.78rem; margin:28px 0 10px 0; letter-spacing:.06em; }}
@media (max-width: 640px) {{
  .etics-hero h1 {{ font-size:1.45rem; }}
  .etiquettes {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .etiquette {{ padding:6px 8px 6px 20px; }}
  .etiquette b {{ font-size:1.25rem; }}
  .etiquette span {{ font-size:.66rem; letter-spacing:.04em; }}
  .tampon {{ font-size:2.2rem !important; padding:4px 14px; }}
}}
</style>
"""

INSIGNE = f"""<svg width="92" height="104" viewBox="0 0 92 104" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Insigne ETICS">
<defs><linearGradient id="or" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6DE7B"/><stop offset=".5" stop-color="{GOLD}"/>
<stop offset="1" stop-color="#8A6B12"/></linearGradient></defs>
<path d="M46 3 L84 16 C84 52 72 82 46 100 C20 82 8 52 8 16 Z" fill="url(#or)" stroke="#5E4A0C" stroke-width="2"/>
<path d="M46 12 L76 22 C76 51 66 75 46 90 C26 75 16 51 16 22 Z" fill="{NAVY}" stroke="#F6DE7B" stroke-width="1.5"/>
<polygon points="46,26 50.5,38 63,38 53,45.5 56.8,58 46,50.5 35.2,58 39,45.5 29,38 41.5,38" fill="url(#or)"/>
<text x="46" y="76" text-anchor="middle" font-family="Oswald, Arial Narrow, sans-serif" font-size="13" font-weight="700"
 fill="#F6DE7B" letter-spacing="2">ETICS</text></svg>"""

# Scene animee en boucle (8 s), facon dessin anime : l'interroge s'enerve, souleve la table et la jette contre la vitre ; le policier sort un
# pistolet a drapeau « BANG! » ; le souffle projette l'interroge contre le mur, il glisse, etoiles, puis tout recommence.
SCENE_CSS = """
.scene * { transform-box: fill-box; }
.scene #s-perso { transform-origin: 50% 100%; animation: s-vol 8s infinite ease-in-out; }
.scene #s-bras { animation: s-frappe 8s infinite; }
.scene #s-tete { animation: s-colere 8s infinite; }
.scene #s-sourcils { animation: s-sourcils 8s infinite; }
.scene #table { transform-origin: 50% 50%; animation: t-lancer 8s infinite ease-in; }
.scene #lampe { transform-origin: 50% 0%; animation: l-balance 8s infinite ease-in-out; }
.scene #vitre { animation: vitre 8s infinite; }
.scene #papier { transform-origin: 50% 50%; animation: p-saut 8s infinite; }
.scene #bam { transform-origin: 50% 50%; animation: bam 8s infinite; }
.scene #o-bras { transform-origin: 50% 0%; animation: o-vise 8s infinite; }
.scene #drapeau { transform-origin: 0% 50%; animation: drapeau 8s infinite; }
.scene #fumee { transform-origin: 0% 50%; animation: fumee 8s infinite; }
.scene #impact { animation: impact 8s infinite; }
.scene #etoiles { transform-origin: 50% 50%; animation: etoiles 8s infinite linear; }
.scene #o-yeux { animation: o-yeux 8s infinite; }
@keyframes s-vol { 0%,47% { transform: translate(0,0) rotate(0); opacity:1; }
  52% { transform: translate(36px,-16px) rotate(16deg); } 54% { transform: translate(42px,-12px) rotate(8deg); }
  57% { transform: translate(40px,-10px) rotate(10deg); } 72% { transform: translate(40px,12px) rotate(28deg); }
  86% { transform: translate(40px,12px) rotate(28deg); opacity:1; } 91% { transform: translate(40px,12px) rotate(28deg); opacity:0; }
  92% { transform: translate(0,0) rotate(0); opacity:0; } 100% { transform: translate(0,0) rotate(0); opacity:1; } }
@keyframes s-frappe { 0%,12% { transform: translate(0,0); } 17% { transform: translate(2px,-10px); }
  21% { transform: translate(8px,-40px); } 25% { transform: translate(-10px,-30px); } 34%,100% { transform: translate(0,0); } }
@keyframes s-colere { 0%,13% { fill:#64748B; } 18%,46% { fill:#DC2626; } 56%,100% { fill:#64748B; } }
@keyframes s-sourcils { 0%,13% { opacity:0; } 16%,48% { opacity:1; } 50%,100% { opacity:0; } }
@keyframes t-lancer { 0%,14% { transform: translate(0,0) rotate(0) scale(1); opacity:1; }
  17% { transform: translate(4px,-10px) rotate(-3deg) scale(1); } 21% { transform: translate(14px,-52px) rotate(-8deg) scale(.9); }
  25% { transform: translate(-60px,-118px) rotate(-110deg) scale(.7); }
  29% { transform: translate(-158px,-74px) rotate(-200deg) scale(.6); }
  31% { transform: translate(-166px,-64px) rotate(-215deg) scale(.6); opacity:1; }
  41% { transform: translate(-196px,95px) rotate(-290deg) scale(.6); opacity:0; }
  92% { transform: translate(-196px,95px) rotate(-290deg) scale(.6); opacity:0; }
  93% { transform: translate(0,0) rotate(0) scale(1); opacity:0; } 100% { transform: translate(0,0) rotate(0) scale(1); opacity:1; } }
@keyframes l-balance { 0%,21% { transform: rotate(0); } 25% { transform: rotate(9deg); } 30% { transform: rotate(-7deg); }
  36% { transform: rotate(4deg); } 42% { transform: rotate(-2deg); } 48%,100% { transform: rotate(0); } }
@keyframes vitre { 0%,28% { opacity:0; } 29%,88% { opacity:1; } 92%,100% { opacity:0; } }
@keyframes p-saut { 0%,17% { transform: translate(0,0) rotate(0); opacity:1; } 21% { transform: translate(20px,-60px) rotate(-60deg); }
  30% { transform: translate(-60px,-96px) rotate(-300deg); } 46% { transform: translate(-120px,60px) rotate(-520deg); opacity:0; }
  92% { transform: translate(-120px,60px) rotate(-520deg); opacity:0; } 93% { transform: translate(0,0) rotate(0); opacity:0; }
  100% { transform: translate(0,0) rotate(0); opacity:1; } }
@keyframes bam { 0%,27% { opacity:0; transform: scale(.3); } 29% { opacity:1; transform: scale(1.2); }
  35% { opacity:1; transform: scale(1); } 39%,100% { opacity:0; transform: scale(.3); } }
@keyframes o-vise { 0%,33% { transform: rotate(0); } 39%,80% { transform: rotate(-90deg); } 86%,100% { transform: rotate(0); } }
@keyframes o-yeux { 0%,30% { opacity:0; } 34%,82% { opacity:1; } 86%,100% { opacity:0; } }
@keyframes drapeau { 0%,44% { transform: scaleX(0); opacity:0; } 47% { transform: scaleX(1.15); opacity:1; }
  50%,78% { transform: scaleX(1); opacity:1; } 81%,100% { transform: scaleX(0); opacity:0; } }
@keyframes fumee { 0%,46% { opacity:0; transform: scale(.4); } 49% { opacity:.9; transform: scale(1); }
  58%,100% { opacity:0; transform: scale(1.6); } }
@keyframes impact { 0%,53% { opacity:0; } 55%,86% { opacity:1; } 90%,100% { opacity:0; } }
@keyframes etoiles { 0%,56% { opacity:0; transform: rotate(0); } 60% { opacity:1; } 86% { opacity:1; transform: rotate(720deg); }
  90%,100% { opacity:0; transform: rotate(760deg); } }
@media (prefers-reduced-motion: reduce) { .scene * { animation: none !important; } }
"""

SALLE = f"""<svg class="scene" width="420" height="170" viewBox="0 0 420 170" xmlns="http://www.w3.org/2000/svg" role="img"
 aria-label="Scène animée : l'interrogé jette la table, le policier sort un pistolet à drapeau, l'interrogé est projeté contre le mur">
<defs><radialGradient id="cone" cx=".5" cy="0" r="1"><stop offset="0" stop-color="#FDE68A" stop-opacity=".55"/>
<stop offset="1" stop-color="#FDE68A" stop-opacity="0"/></radialGradient></defs>
<rect x="404" y="0" width="16" height="170" fill="#16294D"/><line x1="404" y1="0" x2="404" y2="170" stroke="#3B5B99" stroke-width="2"/>
<g id="impact" opacity="0"><path d="M404 70 l-9 -6 m9 6 l-10 4 m10 -4 l-7 12 m7 -12 l-4 -14" stroke="#CBD5E1" stroke-width="1.6"
 fill="none"/></g>
<rect x="10" y="12" width="96" height="62" rx="4" fill="#0F2A55" stroke="#3B5B99"/>
<line x1="22" y1="20" x2="42" y2="64" stroke="#3B5B99" stroke-width="2" opacity=".6"/>
<line x1="36" y1="20" x2="56" y2="64" stroke="#3B5B99" stroke-width="2" opacity=".4"/>
<g id="vitre" opacity="0"><path d="M58 43 l-22 -14 m22 14 l26 -18 m-26 18 l-30 16 m30 -16 l32 12 m-32 -12 l4 30 m-4 -30 l-2 -30
 m-12 6 l6 8 m18 -4 l-8 10 m-18 16 l10 -8 m22 4 l-12 -6" stroke="#DBEAFE" stroke-width="1.3" fill="none"/></g>
<g id="lampe"><line x1="230" y1="0" x2="230" y2="32" stroke="#94A3B8" stroke-width="2"/>
<path d="M214 32 h32 l-8 12 h-16 z" fill="#CBD5E1"/>
<path d="M222 44 L150 150 L310 150 L238 44 Z" fill="url(#cone)"/></g>
<g id="table"><rect x="150" y="112" width="160" height="8" rx="2" fill="#94A3B8"/>
<rect x="160" y="120" width="6" height="34" fill="#64748B"/><rect x="294" y="120" width="6" height="34" fill="#64748B"/></g>
<rect id="papier" x="206" y="104" width="34" height="8" rx="1" fill="#F7F3EA"/>
<g id="bam" opacity="0"><g transform="translate(-200 -52) scale(1.25) translate(-58 -10)">
 <polygon points="286,72 292,82 304,78 298,88 310,94 296,96 298,108 288,99 278,106 280,94 268,90 280,86"
 fill="{TAPE}" stroke="#111" stroke-width="1"/><text x="289" y="93" text-anchor="middle" font-family="Oswald,Arial Narrow,sans-serif"
 font-size="7.5" font-weight="700" fill="#111">CRASH</text></g></g>
<!-- policier : uniforme bleu vif, casquette et insigne dores -->
<g id="policier">
 <path d="M100 150 q2 -44 22 -44 q20 0 22 44 z" fill="#2563EB"/>
 <polygon points="114,116 116,121 121,121 117,124 119,129 114,126 109,129 111,124 107,121 112,121" fill="{GOLD}"/>
 <circle cx="122" cy="92" r="12" fill="#2563EB"/>
 <rect x="108" y="77" width="28" height="7" rx="2" fill="{NAVY}"/><rect x="104" y="83" width="36" height="3" rx="1.5" fill="{NAVY}"/>
 <circle cx="122" cy="80" r="2" fill="{GOLD}"/>
 <g id="o-yeux" opacity="0"><rect x="124" y="89" width="9" height="2.4" rx="1" fill="#0B1730"/></g>
 <g id="o-bras"><rect x="134" y="110" width="7" height="24" rx="3.5" fill="#1D4ED8"/>
  <rect x="133" y="132" width="9" height="12" rx="1.5" fill="#1F2937"/><rect x="135" y="142" width="5" height="8" rx="1" fill="#1F2937"/></g>
</g>
<g id="fumee" opacity="0"><circle cx="182" cy="110" r="5" fill="#E2E8F0"/><circle cx="188" cy="106" r="4" fill="#E2E8F0"/></g>
<g id="drapeau" opacity="0"><line x1="178" y1="111" x2="198" y2="111" stroke="#E2E8F0" stroke-width="1.6"/>
 <rect x="198" y="99" width="48" height="22" rx="2" fill="#fff" stroke="{RED}" stroke-width="1.5"/>
 <text x="222" y="115" text-anchor="middle" font-family="Oswald,Arial Narrow,sans-serif" font-size="12" font-weight="700"
 fill="{RED}" letter-spacing="1">BANG!</text></g>
<!-- interroge : gris, devient rouge de colere -->
<g id="s-perso">
 <path d="M320 150 q2 -44 22 -44 q20 0 22 44 z" fill="#475569"/>
 <circle id="s-tete" cx="342" cy="92" r="12" fill="#64748B"/>
 <g id="s-sourcils" opacity="0"><line x1="332" y1="86" x2="339" y2="89" stroke="#111" stroke-width="2"/>
  <line x1="345" y1="89" x2="352" y2="86" stroke="#111" stroke-width="2"/></g>
 <g id="s-bras"><rect x="296" y="106" width="30" height="7" rx="3.5" fill="#475569"/><circle cx="296" cy="109.5" r="5" fill="#64748B"/></g>
</g>
<g id="etoiles" opacity="0"><text x="396" y="62" font-size="11" fill="{TAPE}">&#9733;</text>
 <text x="384" y="76" font-size="8" fill="{TAPE}">&#9733;</text><text x="404" y="80" font-size="9" fill="{TAPE}">&#9733;</text></g>
</svg>"""

DOSSIERS = f"""<svg width="260" height="120" viewBox="0 0 260 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Dossiers d'affaires">
<g transform="rotate(-8 80 70)"><path d="M20 30 h40 l8 8 h82 v70 h-130 z" fill="#E9DFC6" stroke="#B8A57A"/></g>
<g transform="rotate(4 140 70)"><path d="M70 26 h40 l8 8 h82 v72 h-130 z" fill="{PAPER}" stroke="#B8A57A"/>
<rect x="84" y="50" width="70" height="5" fill="#CBBE9C"/><rect x="84" y="62" width="96" height="5" fill="#CBBE9C"/>
<rect x="84" y="74" width="60" height="5" fill="#CBBE9C"/>
<g transform="rotate(-12 170 86)"><rect x="140" y="74" width="66" height="24" rx="4" fill="none" stroke="{RED}" stroke-width="3"/>
<text x="173" y="91" text-anchor="middle" font-family="Oswald,sans-serif" font-size="12" font-weight="700" fill="{RED}" letter-spacing="2">CLASSE</text></g></g>
</svg>"""


def hero(sous_titre, chips):
    puces = "".join(f"<span class='chip'>{c}</span>" for c in chips)
    return f"""<style>{SCENE_CSS}</style><div class="etics-hero"><div class="barre"><span class="r"></span><span class="b"></span><span class="r"></span>
<span class="b"></span><span class="r"></span><span class="b"></span></div>
<div class="ligne"><div>{INSIGNE}</div><div><h1>ETICS — Unité d'analyse des interrogatoires</h1>
<div class="sous">{sous_titre}</div><div class="chips">{puces}</div></div><div class="illu">{SALLE}</div></div></div>"""


def ruban(texte):
    return f"<div class='etics-ruban'><div>{(texte + ' &nbsp;&nbsp;—&nbsp;&nbsp; ') * 4}</div></div>"
