"""Compare paired AUC differences at the fixed locations on identical scales."""
from html import escape
from math import ceil, floor


def render(rows: list[dict], sites: dict, summary: dict) -> str:
    names = {'savi': 'SAVI', 'msavi2': 'MSAVI2'}
    locations = sorted({(s['lon'], s['site']) for s in sites.values()})
    lookup = {(r['site'], r['year']): r for r in rows}
    scores = [r['vs_' + k] for r in rows if r['exclusion'] is None for k in names]
    # Include the complete practical tie band and round outward to whole ticks.
    step = max(1, ceil((max(.01, *scores) - min(-.01, *scores)) * 100 / 5))
    lo = floor(min(-.01, *scores) * 100 / step) * step
    hi = ceil(max(.01, *scores) * 100 / step) * step
    top, row_h = 196, 29
    bottom = top + row_h * len(locations)
    width, height = 1100, bottom + 102
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"',
        ' role="img" aria-labelledby="heading description" font-family="Arial,sans-serif" font-size="15" fill="#163041">',
        '<title id="heading">Simplified CCTTI against SAVI and MSAVI2 on new locations</title>',
        '<desc id="description">Each point is one spring at one location. Positive values favor simplified CCTTI. '
        'The shaded middle band spans differences within 0.01 AUC. The two panels share a scale.</desc>',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="26" y="40" font-size="25" font-weight="bold">How much did simplified CCTTI change the score?</text>',
        '<text x="26" y="69" font-size="17">AUC difference for winter cereals. Left of zero favors the standard. Right of zero favors simplified CCTTI.</text>',
        '<circle cx="32" cy="96" r="5" fill="#006a72"/><text x="47" y="101">Spring 2020</text>',
        '<rect x="169" y="91" width="10" height="10" fill="#a6481a"/><text x="188" y="101">Spring 2021</text>',
        '<rect x="317" y="88" width="24" height="15" fill="#e2ebf2"/><text x="350" y="101">Practical tie (±0.01)</text>',
        '<text x="549" y="101" fill="#42586b">Missing points indicate excluded observations.</text>',
        '<text x="26" y="159" font-size="16" font-weight="bold">Location</text>',
        '<text x="26" y="179" font-size="13" fill="#42586b">West to east</text>',
    ]
    for i, (_, name) in enumerate(locations):
        y = top + i * row_h
        parts.append(f'<text x="26" y="{y+19}">{escape(name)}</text>')
        parts.append(f'<path d="M26 {y+row_h}H1070" stroke="#e5ebef"/>')
    for start, (k, label) in zip((218, 678), names.items()):
        def x(d):
            return start + (d * 100 - lo) * 377 / (hi - lo)

        parts.append(f'<text x="{start}" y="140" font-size="19" font-weight="bold">Simplified CCTTI − {label}</text>')
        parts.append(f'<rect x="{x(-.01):.2f}" y="{top}" width="{x(.01)-x(-.01):.2f}" height="{bottom-top}" fill="#e2ebf2" fill-opacity=".78"/>')
        for t in range(lo, hi + 1, step):
            xx = x(t / 100)
            tick = f'{t/100:+.2f}' if t else '0'
            color = '#455f70' if t == 0 else '#cbd7df'
            parts.append(f'<text x="{xx:.2f}" y="177" text-anchor="middle">{tick}</text>')
            parts.append(f'<path d="M{xx:.2f} {top}V{bottom}" stroke="{color}"/>')
        for i, (_, name) in enumerate(locations):
            for year, offset in [(2020, 9), (2021, 20)]:
                r = lookup[name, year]
                if r['exclusion']:
                    continue
                value = r['vs_' + k]
                xx, yy = x(value), top + row_h * i + offset
                title = f'<title>{escape(name)}, {year} vs {label}   {value:+.5f} AUC</title>'
                if year == 2020:
                    parts.append(f'<circle class="observation" cx="{xx:.2f}" cy="{yy}" r="4.8" fill="#006a72">{title}</circle>')
                else:
                    parts.append(f'<rect class="observation" x="{xx-4.3:.2f}" y="{yy-4.3}" width="8.6" height="8.6" fill="#a6481a">{title}</rect>')
        result = summary['main'][k]
        lower, upper = result['interval']
        parts.append(f'<text x="{start}" y="{bottom+32}" font-size="17" font-weight="bold">Mean difference {result["mean"]:+.5f} AUC</text>')
        parts.append(f'<text x="{start}" y="{bottom+56}">97.5% interval [{lower:+.5f}, {upper:+.5f}]</text>')
    parts.append(f'<text x="26" y="{bottom+86}" font-size="14" fill="#42586b">Locations carry equal weight within spring. The two springs carry equal weight in the mean. Intervals resample locations.</text></svg>')
    return '\n'.join(parts) + '\n'
