"""Actual acquisition days beside field AUCs and the cost of a missed peak."""
from datetime import date

from wheat_timing import DATES
from wheat_score import outcome


def day(d):
    return (date.fromisoformat(d)-date(int(d[:4]),4,10)).days


def short(d):
    return ('Apr','May','Jun')[int(d[4:6])-4]+' '+str(int(d[6:]))


def render(fields,rows):
    scored = {r['site']:r for r in rows}
    h = 209+len(fields)*42+96
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" width="1270" height="{h}" viewBox="0 0 1270 {h}" fill="#163041" font-family="Arial,sans-serif" font-size="16">',
           '<title id="title">Selecting a spring image for simplified CCTTI</title>',
           '<desc id="desc">The triangle is the predicted target day. A ring marks the nearest representative. The best score is underlined. The gap is the difference between that best score and the ringed date score.</desc>',
           '<rect width="100%" height="100%" fill="#fff"/>']

    def label(x,y,value,style='',anchor='middle'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" {style}>{value}</text>')

    def pos(d):
        return 172+8*day(d)

    def triangle(x,y):
        svg.append(f'<path d="M{x-6} {y-15}h12l-6 9z" fill="#18344a"/>')

    def ring(x,y):
        svg.append(f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="#006c62" stroke-width="2"/>')

    bold = 'font-weight="bold"'
    muted = 'fill="#486475"'
    label(26,46,'How close did the spring forecast get?',bold+' font-size="31"','start')
    label(27,78,'Simplified CCTTI  /  Winter versus spring wheat in Québec  /  A higher AUC means better separation of declared fields.', 'font-size="18"','start')
    triangle(36,130)
    label(54,124,'Weather target',anchor='start')
    ring(223,119)
    label(241,124,'Chosen image',anchor='start')
    svg.append('<circle cx="405" cy="119" r="4" fill="#49647b"/>')
    label(422,124,'Other image',anchor='start')
    label(604,124,'Best AUC',bold+' text-decoration="underline"')
    label(706,124,'Gap = best observed AUC minus chosen AUC',muted,'start')
    for x,txt in [(42,'Site'),(111,'Year'),(813,'Pick'),(926,'Early'),(1016,'Middle'),(1106,'Late'),(1210,'Gap')]:
        label(x,178,txt,bold)
    for x,s in [(172,'Apr 10'),(340,'May 1'),(452,'May 15'),(588,'Jun 1'),(732,'Jun 19')]:
        label(x,178,s,muted)
    svg.append('<path d="M24 191 H1249" stroke="#82a0ab"/>')
    for i,f in enumerate(fields):
        y = 214+i*42
        k = f['site']
        r = scored.get(k)
        if i%2==1:
            svg.append(f'<rect x="20" y="{y-21}" width="1230" height="42" fill="#f1f6f7"/>')
        label(42,y+5,k,bold)
        label(111,y+5,f['year'])
        svg.append(f'<path d="M172 {y} H732" stroke="#b1c5cf"/>')
        triangle(pos(f['target']),y)
        for j,s in enumerate(DATES):
            d = f[s]
            picked = d and d==f['heat']
            if d:
                x = pos(d)
                color = '#006c62' if picked else '#49647b'
                svg.append(f'<circle class="image" cx="{x}" cy="{y}" r="4" fill="{color}"/>')
                if picked:
                    ring(x,y)
            if r:
                v = r[s+'_simple']
                style = (bold+' fill="#006c62"') if picked else ''
                if v==r['best']:
                    style += ' text-decoration="underline" font-weight="700"' if not picked else ' text-decoration="underline"'
                label(926+j*90,y+5,'—' if v is None else f'{v:.3f}',style)
        label(813,y+5,short(f['heat']) if f['heat'] else '—',bold+' fill="#006c62"')
        if not r:
            label(1045,y+5,f['status'],muted)
            continue
        gap = r['heat_regret']
        color = '#8e3a1d' if outcome(gap)=='win' else '#006c62'
        label(1210,y+5,f'{gap:.3f}',f'class="gap" fill="{color}" '+bold)
    label(26,h-52,'A dash marks a missing observation. Scores use the same fields and pixel centers across available dates at a site.',muted,'start')
    label(26,h-24,'Gaps use unrounded scores. A gap up to 0.01 counts as near best. The forecast cannot identify the peak between images.',muted,'start')
    return '\n'.join([*svg,'</svg>',''])
