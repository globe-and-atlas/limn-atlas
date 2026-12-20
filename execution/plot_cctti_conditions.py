"""Show the frozen rule and the observed paired differences on common axes."""
from html import escape
import math


def render(rows: list[dict], cutoff: float) -> str:
    rows = [r for r in rows if r['delta'] is not None]
    low = min(-.01, math.floor(min(r['delta'] for r in rows) * 100) / 100)
    high = max(.01, math.ceil(max(r['delta'] for r in rows) * 100) / 100)
    height = 286
    y = lambda d: 160 + (high - d) * height / (high - low)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="586" viewBox="0 0 1020 586"',
             ' font-family="Arial,sans-serif" font-size="14" fill="#152f40" role="img" aria-labelledby="title desc">',
             '<title id="title">Does the soil adjustment help more in scenes with a stronger soil signal?</title>',
             '<desc id="desc">Dots show adjusted AUC minus NDVI AUC. The right side of each panel is where the rule selects the adjustment. Horizontal bars mark the group means.</desc>',
             '<rect width="1020" height="586" fill="white"/>',
             '<text x="30" y="38" font-size="24" font-weight="bold">When does the soil adjustment help?</text>',
             '<text x="30" y="66" font-size="16">Each dot is a location. Above zero the adjustment helps. Thick bars show the mean change in each group.</text>',
             '<text x="30" y="98" font-size="14" font-weight="bold">Change in AUC from NDVI</text>']
    step = max(1, math.ceil((high - low) * 100 / 8))
    ticks = sorted(set([0, -1, 1] + [i for i in range(round(low * 100), round(high * 100) + 1) if i % step == 0]))
    for start, year in [(85, 2020), (575, 2021)]:
        subset = [r for r in rows if r['year'] == year]
        x = lambda f: start + f * 408
        cut = x(cutoff)
        parts.append(f'<text x="{start}" y="130" font-size="18" font-weight="bold">{year}   ·   {len(subset)} sites</text>')
        parts.append(f'<rect x="{cut:.1f}" y="146" width="{x(1)-cut:.1f}" height="314" fill="#e0f2ed"/>')
        for t in ticks:
            yy = y(t / 100)
            label = f'{t / 100:+.2f}' if t else '0'
            color = '#46606c' if t == 0 else '#c5d4da'
            parts.append(f'<path d="M{start} {yy:.2f}h408" stroke="{color}"/>')
            parts.append(f'<text x="{start-9}" y="{yy+5:.2f}" text-anchor="end">{label}</text>')
        parts.append(f'<path d="M{cut:.2f} 146v314" stroke="#157361" stroke-dasharray="5 4"/>')
        for v in (0, .25, .5, cutoff, 1):
            parts.append(f'<text x="{x(v):.2f}" y="482" text-anchor="middle">{v:.0%}</text>')
        for upper, color, left, right in [(False, '#865021', start, cut), (True, '#066358', cut, x(1))]:
            group = [r for r in subset if r['high'] == upper]
            if not group:
                continue
            mean = sum(r['delta'] for r in group) / len(group)
            parts.append(f'<path d="M{left+3:.2f} {y(mean):.2f}H{right-3:.2f}" stroke="{color}" stroke-width="3.5"/>')
            for r in group:
                tip = escape(f"{r['site']}, {year}   {r['fraction']:.1%}   {r['delta']:+.5f} AUC")
                parts.append(f'<circle cx="{x(r["fraction"]):.2f}" cy="{y(r["delta"]):.2f}" r="5.0" fill="{color}" fill-opacity=".78" stroke="white"><title>{tip}</title></circle>')
                if r['delta'] > .01:
                    edge = r['fraction'] > .85
                    anchor = 'end' if edge else 'start'
                    xx = x(r['fraction']) + (-9 if edge else 9)
                    name = escape(r['site'].rsplit(' ', 1)[0])
                    parts.append(f'<text x="{xx:.2f}" y="{y(r["delta"])+4:.2f}" text-anchor="{anchor}" fill="{color}" font-size="13">{name}</text>')
            label = f"{mean:+.5f}  (n={len(group)})"
            parts.append(f'<text x="{(left+right)/2:.1f}" y="510" text-anchor="middle" font-size="13" fill="{color}" font-weight="bold">{label}</text>')
    parts.append('<text x="510" y="546" text-anchor="middle" font-size="16" font-weight="bold">Share of sampled land with positive BSI and NDVI from 0.10 to below 0.40</text>')
    parts.append('<text x="510" y="571" text-anchor="middle">The shaded area starts at the frozen 70.98% cutoff. Practical wins exceed +0.01 AUC. Losses fall below −0.01.</text></svg>')
    return '\n'.join(parts) + '\n'
