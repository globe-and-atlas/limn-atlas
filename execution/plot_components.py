"""Render a self-contained, script-free chart for each matched comparison."""
from html import escape

DESCRIPTIONS = {
    'CCTTI': ('Green fields', 'NDVI', 'The floor treats every NDVI at or below 0.25 as equal. The soil-only branch keeps the original NDVI ordering within a fixed soil value. The labels are crop classes, not dated field observations.'),
    'BH-DFSI': ('Fire perimeters', 'low NBR', 'Within 250 m of the mapped edge. Compare adding soil first with adding vegetation first. The final cap limits scores to one. The two-date dNBR uses an extra observation. This test did not measure severity or debris flow.'),
    'CD-UAI': ('River turbidity', 'red–green contrast', 'Rank correlation with gauge readings. The floor assigns zero to contrasts below −0.05. The water gate suppresses pixels where shortwave infrared equals or exceeds red. A high correlation does not establish concentration or source.'),
    'MEPSI': ('Permanent water', 'NDWI', 'The water, vegetation and red-edge rules each exclude observations. “Only” applies a single gate. “Without” keeps the other two. Labels describe historical water occurrence.'),
    'TFIDI': ('Intermittent water', 'NDWI', 'The upper gate removes NDWI of 0.4 or higher. The lower gate removes NDWI of −0.1 or lower. The third gate limits shortwave infrared. The target is an occurrence class, not the tide at acquisition.'),
    'HSAI': ('Built and bare ground', 'bare soil index', 'The planned rival was the bare soil index. Low NDVI was added after scoring. A match with WorldCover cannot establish shade access.'),
    'PCADI': ('Mapped pavement', 'low brightness', 'Both bright and dark pavement count here. A win over a below-chance rival may still mean very poor separation. See the asphalt test separately.'),
    'PCADI-ASPHALT': ('Asphalt only', 'low brightness', 'Inconclusive. Only Las Vegas met the two 500-pixel class minimums. Three qualifying sites were required. No site qualified for the concrete contrast.'),
}

STYLE = """
:root{color-scheme:dark;font:16px/1.5 system-ui,sans-serif;color:#edf3fa;background:#0a0b10}
body{max-width:1072px;margin:auto;padding:22px clamp(16px,4vw,44px) 80px}
a{color:#6ee1fa;text-underline-offset:4px}nav{display:flex;flex-wrap:wrap;gap:10px 24px}
h1{font-size:clamp(2.3rem,5vw,4.3rem);line-height:1.04;letter-spacing:-.055em;margin:48px 0 18px}
h2{margin:0 0 10px;letter-spacing:-.025em}p{max-width:76ch;color:#bdc9d8}
section{border-top:1px solid #394352;margin-top:38px;padding-top:22px;scroll-margin:12px}
small,nav,.key,output{font:13px/1.5 ui-monospace,monospace}small,.full{color:#67e6fc}
details{border:1px solid #2a3444;margin:8px 0;background:#101520;border-radius:5px}
summary{padding:14px 16px;cursor:pointer}summary:hover{background:#1a2430}
summary .key{float:right}summary::after{display:block;content:"";clear:both}
.row{display:grid;grid-template-columns:minmax(125px,27%) 1fr 70px;align-items:center;gap:12px;padding:6px 18px;font-size:.88rem}
.track{background:#303949;height:4px;border-radius:3px;position:relative}
.track:before{content:"";position:absolute;left:50%;height:14px;top:-5px;border-left:1px solid #8695a8}
.track i{position:absolute;border-radius:50%;background:currentColor;width:10px;height:10px;top:-3px;transform:translateX(-50%)}
.baseline{color:#ffce86}output{text-align:right}.axis{display:flex;justify-content:space-between;color:#afbac9;font-size:12px}
details[open]{padding-bottom:14px}.legend{margin:18px 0;font-size:.92rem}
@media(max-width:600px){.row{grid-template-columns:minmax(94px,39%) 1fr 55px;gap:8px;padding:6px 11px;font-size:.79rem}summary .key{float:none;display:block;margin:6px 0 0 18px}output{font-size:12px}}
@media print{details{break-inside:avoid}}
"""


def render(rows: list[dict]) -> str:
    nav = ''.join(f'<a href="#{r}">{r}</a>' for r in DESCRIPTIONS)
    parts = [f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Limn Atlas · Formula components</title><style>{STYLE}</style>
<body><nav><a href="https://globe-and-atlas.github.io/limn-atlas/">← Limn Atlas</a><a href="experiment-1.csv">Replication CSV</a>
<a href="experiment-2.csv">Component CSV</a>
<a href="https://github.com/globe-and-atlas/limn-atlas/tree/main/docs/evidence">Methods</a></nav>
<main><h1>What changed the score?</h1><small>GSIA v4.9 · 7 formulas · 29 comparisons · 20 December 2026</small>
<p>Open a site to compare variants on the same observations. Each row is a separate calculation. Read the named branches independently. The alternatives were examined after seeing the original results.</p>
<p>AUC measures separation between two mapped classes. Chance is 0.5. Spearman correlation measures agreement in rank, with zero indicating no rank correlation. Higher is better here. Neither establishes independent validation.</p>
<p class="legend"><span class="baseline">Baseline</span> → <span class="full">Full formula</span> · The center tick marks 0.5 AUC or zero correlation. Values round to four decimals.</p>
<nav>{nav}</nav>"""]
    for record, (title, rival, note) in DESCRIPTIONS.items():
        subset = [r for r in rows if r['record'] == record]
        parts.append(f'<section id="{record}"><small>{record}</small><h2>{title}</h2><p>{note}</p>')
        for index, site in enumerate(dict.fromkeys(r['site'] for r in subset)):
            data = {r['stage']: r['value'] for r in subset if r['site'] == site}
            rho = record == 'CD-UAI'
            axis = ('−1', '0', '1') if rho else ('0', '0.5', '1')
            heading = 'Spearman ρ' if rho else 'AUC'
            opened = ' open' if index == 0 or site.startswith('Sacramento') else ''
            parts.append(f'<details{opened}><summary>{escape(site)}<span class="key">{heading} · '
                         f'<span class="baseline">{data["baseline"]:.4f}</span> → '
                         f'<span class="full">{data["full"]:.4f}</span></span></summary>')
            parts.append('<div class="row"><span></span><div class="axis">' +
                         ''.join(f'<span>{tick}</span>' for tick in axis) + '</div></div>')
            for stage, value in data.items():
                position = 50 * (1 + value) if rho else 100 * value
                cls = stage if stage in ('baseline', 'full') else 'variant'
                label = {'baseline': rival, 'full': 'Full formula', 'dNBR': 'dNBR (two dates)'}.get(stage, stage)
                parts.append(f'<div class="row {cls}"><span>{escape(label)}</span><span class="track" aria-hidden="true">'
                             f'<i style="left:{position:.4f}%"></i></span><output>{value:.4f}</output></div>')
            parts.append('</details>')
        parts.append('</section>')
    parts.append('<p>Contains modified Copernicus Sentinel data (2021–2024). Reference sources include CAL FIRE, USGS, USDA CDL, EC JRC/Google, ESA WorldCover and © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</p></main></body></html>\n')
    return ''.join(parts)
