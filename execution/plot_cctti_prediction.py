"""Four spring observations per site. Mark gains and losses on a common margin."""
from datetime import datetime
from html import escape

from cctti_rivals import practical_result


def render(cases):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="926" height="748" viewBox="0 0 926 748"',
        ' role="img" aria-labelledby="t d" font-family="Arial,sans-serif" fill="#162f42" font-size="15">',
        '<title id="t">Simplified CCTTI at three locations over four springs</title>',
        '<desc id="d">Each cell is the change in AUC from one reference. In Lewistown three '
        'observations beat both soil-adjusted standards. None there beat NDVI by the same margin.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="26" y="41" font-size="25" font-weight="bold">When did simplified CCTTI help?</text>',
        '<text x="26" y="70" font-size="16">AUC difference from each reference. Higher values favor simplified CCTTI.</text>',
    ]
    palette = dict(wins=('#c4eadd', '#00544a'), ties=('#eef2f6', '#35495c'), losses=('#f9d9c6', '#8a3514'))
    for x, key, title in [(26, 'wins', 'Gain above 0.01'), (233, 'ties', 'Within ±0.01'),
                          (422, 'losses', 'Loss beyond 0.01')]:
        parts.append(f'<rect x="{x}" y="89" width="21" height="15" fill="{palette[key][0]}"/>')
        parts.append(f'<text x="{x+30}" y="102">{title}</text>')
    parts.append('<text x="26" y="140" font-weight="bold">Location</text>')
    parts.append('<text x="216" y="140" font-weight="bold">Image date</text>')
    refs = ('ndvi', 'savi', 'msavi2')
    for i, k in enumerate(refs):
        parts.append(f'<text x="{427+190*i}" y="140" text-anchor="middle" font-weight="bold">vs {k.upper()}</text>')
    by_key = {r['key']: r for r in cases}
    for j, code in enumerate(('CON', 'LEW', 'LIM')):
        top = 155 + 181 * j
        name = escape(by_key['2020-' + code]['site'])
        parts.append(f'<text x="26" y="{top+24}" font-size="18" font-weight="bold">{name}</text>')
        for row, year in enumerate(range(2020, 2024)):
            r = by_key[f'{year}-{code}']
            y = top + 41 * row
            if row == 2:
                parts.append(f'<path d="M26 {y-2}H900" stroke="#8c9aa8" stroke-dasharray="5 4"/>')
                parts.append(f'<text x="26" y="{y+24}" fill="#516575">Return visits</text>')
            date = datetime.strptime(r['date'], '%Y%m%d').strftime('%d %b %Y')
            parts.append(f'<text x="216" y="{y+24}">{date}</text>')
            for i, k in enumerate(refs):
                delta = r['simple'] - r[k]
                bg, fg = palette[practical_result(delta)]
                x = 335 + 190 * i
                parts.append(f'<rect x="{x}" y="{y}" width="184" height="37" rx="3" fill="{bg}"/>')
                parts.append(f'<text class="score" x="{x+92}" y="{y+25}" text-anchor="middle" '
                             f'fill="{fg}" font-size="17" font-weight="bold">{delta:+.5f}</text>')
    parts.append('<text x="26" y="724" font-size="14" fill="#465f70">The dashed lines separate the original images from the later springs. Each comparison uses the same field pixels.</text></svg>')
    return '\n'.join(parts) + '\n'
