"""Show warning outcomes for each site and quarter from the sealed score table."""
import argparse
import csv
from html import escape
from pathlib import Path

from water_warning import OUT, ROSTER


def render(source: Path, target: Path):
    with source.open() as f:
        rows = {r['scene']:r for r in csv.DictReader(f)}
    colors = {'Hit':('#c1eadb','#0d503f'),'False':('#ffe6ae','#754000'),
              'Miss':('#f8c9c2','#802e28'),'Clear':('#e4ebf1','#415466'),
              '—':('#f5f7f8','#56606b')}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="636" viewBox="0 0 1000 636" role="img" aria-labelledby="title desc">',
           '<title id="title">Sentinel-2 water warnings by location</title>',
           '<desc id="desc">Each cell compares the image-only warning with a historical water reference. Full results are in scores.csv.</desc>',
           '<rect width="1000" height="636" fill="#ffffff"/>',
           '<g font-family="system-ui,sans-serif" fill="#183344">']

    def label(x,y,text,size=14,bold=False,color='#183344',anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" fill="{color}" text-anchor="{anchor}">{escape(text)}</text>')

    label(22,37,'Did the warning catch the failure?',26,True)
    label(22,65,'2021  /  Sentinel-2 scene classification compared with persistent water and dry land',15)
    for i,(key,explain) in enumerate(zip(colors,('Caught failure','False warning','Missed failure','Correct silence','No score'))):
        x = 22+194*i
        bg,fg = colors[key]
        svg.append(f'<rect x="{x}" y="84" width="54" height="26" rx="4" fill="{bg}"/>')
        label(x+27,102,key,13,True,fg,'middle')
        label(x+62,102,explain,13)
    for side,heading in enumerate(('Coastal sites','Inland sites')):
        x = 22+490*side
        label(x,150,heading,17,True)
        for q in range(4):
            label(x+248+60*q,150,f'Q{q+1}',14,True,anchor='middle')
    for i,(k,site) in enumerate(ROSTER.items()):
        x,y = 22+490*(i//12),165+38*(i%12)
        label(x,y+21,site['site'].split(',')[0],14)
        for q in range(4):
            r = rows.get(f'{k}-Q{q+1}')
            key = '—'
            if r:
                key = {('True','True'):'Hit',('True','False'):'False',
                       ('False','True'):'Miss',('False','False'):'Clear'}[r['warning'],r['failure']]
            bg,fg = colors[key]
            cx = x+248+60*q
            svg.append(f'<rect x="{cx-28}" y="{y}" width="56" height="32" rx="4" fill="{bg}"/>')
            label(cx,y+21,key,13,True,fg,'middle')
    target.write_text('\n'.join(svg+['</g></svg>','']))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    folder = p.parse_args().folder
    render(folder/'scores.csv',folder/'warnings.svg')
