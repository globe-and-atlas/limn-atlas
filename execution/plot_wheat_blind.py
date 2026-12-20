"""Render field-level AUC differences across the three frozen date windows."""
from wheat_blind import REFS, WINDOWS
from wheat_score import outcome


def render(table, fields, summary):
    colors = dict(win=('#caeee1', '#045748'), tie=('#edf2f5', '#344f5e'), loss=('#f9d8c5', '#863913'))
    n = summary['sites']
    ordered = sorted(fields, key=lambda a: (a['status'] != 'primary', a['site']))
    lookup = {(r['site'], r['stage']): r for r in table}
    y0 = 227
    boundary = y0 + n * 39
    finish = y0 + len(fields)*39 + (44 if n < len(fields) else 0)
    h = finish + 99
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="t desc" width="1160" height="{h}" viewBox="0 0 1160 {h}"',
        ' font-family="Arial,sans-serif" font-size="15" fill="#142e43">',
        '<title id="t">Field rankings for Québec wheat declarations</title>',
        f'<desc id="desc">Simplified CCTTI minus each standard in three spring windows. '
        f'{n} sites qualified for the primary comparison. Each field counts once per date.</desc>',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="25" y="40" font-size="26" font-weight="bold">Winter wheat versus spring wheat in Québec</text>',
        '<text x="25" y="70" font-size="17">Change in AUC from each standard. Positive values favor simplified CCTTI. Each row follows the same fields.</text>',
    ]
    for x, name, label in [(26, 'win', 'Gain above 0.01'), (219, 'tie', 'Within ±0.01'), (396, 'loss', 'Loss beyond 0.01')]:
        parts.append(f'<rect x="{x}" y="90" width="22" height="15" fill="{colors[name][0]}"/>')
        parts.append(f'<text x="{x+31}" y="103">{label}</text>')
    parts.append('<text x="624" y="103" fill="#526876">A dash marks a missing comparison.</text>')
    parts.append('<text x="26" y="172" font-weight="bold">Site</text>')
    parts.append('<text x="83" y="172" font-size="14">Fields</text>')
    for j, (stage, label) in enumerate(zip(WINDOWS, ('10–30 April', '1–25 May', '26 May–19 June'))):
        x = 153 + j * 334
        parts.append(f'<text x="{x+155}" y="141" text-anchor="middle" font-size="18" font-weight="bold">{label} 2021</text>')
        for i, k in enumerate(REFS):
            xx = x + 104*i + 51
            parts.append(f'<text x="{xx}" y="172" font-weight="bold" text-anchor="middle">vs {k.upper()}</text>')
            if n:
                delta = summary['windows'][stage][k]['gain']
                parts.append(f'<text x="{xx}" y="207" text-anchor="middle" font-weight="bold">{delta:+.5f}</text>')
    parts.append('<path d="M25 182H1130M25 216H1130" stroke="#82a0ab"/>')
    parts.append('<text x="26" y="207" font-weight="bold">Site mean</text>')
    if n < len(fields):
        parts.append(f'<text x="26" y="{boundary+27}" font-size="15" font-weight="bold">Outside the three-date mean</text>')
    for idx, f in enumerate(ordered):
        y = y0 + idx*39 + (44 if idx >= n else 0)
        site = f['site']
        parts.append(f'<text x="26" y="{y+22}" font-weight="bold">{site}</text>')
        parts.append(f'<text x="103" y="{y+22}" text-anchor="middle">{f["winter"]+f["spring"]}</text>')
        for j, stage in enumerate(WINDOWS):
            r = lookup[site, stage]
            for i, k in enumerate(REFS):
                x = 153 + 334*j + 104*i
                value = r['vs_'+k]
                bg, fg = colors[outcome(value)] if value is not None else ('#f7f8f9', '#596874')
                label = f'{value:+.5f}' if value is not None else '–'
                parts.append(f'<rect x="{x}" y="{y}" width="101" height="35" rx="3" fill="{bg}"/>')
                parts.append(f'<text class="score" x="{x+50}" y="{y+23}" fill="{fg}" text-anchor="middle">{label}</text>')
    parts.append(f'<text x="26" y="{finish+32}" font-size="15">Means use only the {n} complete sites with at least ten fields of each type. Color uses unrounded differences.</text>')
    parts.append(f'<text x="26" y="{finish+62}" font-size="14" fill="#496374">Sources   ·   La Financière agricole du Québec, BDPPAD 2021     /     Modified Copernicus Sentinel data 2021     /     Limn Atlas</text></svg>')
    return '\n'.join(parts)+'\n'
