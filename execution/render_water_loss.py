"""Map the processing steps on the original two sets of lost wet cells."""
import argparse
from base64 import b64encode
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from water_loss_diagnosis import load, on_grid, old, w, OUT, BANDS, CASES, classes, analyze


def render(folder):
    report = analyze()
    sources = w.prior.read_json(OUT/'case-sources.json')
    cogs = w.prior.read_json(OUT/'cog-sources.json')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="624" viewBox="0 0 1150 624" role="img">',
           '<title>Where green fell below or tied both infrared bands</title>',
           '<rect width="1150" height="624" fill="#f7f9fa"/>',
           '<g fill="#143448" font-family="system-ui,sans-serif">']
    def label(x,y,text,size=16,weight=400,anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{text}</text>')
    label(22,35,'Where green fell below or tied both infrared bands',25,650)
    label(22,64,'Orange marks the affected subset of the final losses. Blue shows Landsat water. White areas are excluded.')
    for i,title in enumerate(('Top of atmosphere','Signed surface','Archive, unrounded','Scored grid')):
        label(293+i*242,102,title,17,600,'middle')
    for line,key in enumerate(CASES):
        y = 116+242*line
        label(18,y+70,'Derwent' if line==0 else 'St Georges',18,650)
        label(18,y+93,'22 Jul 2024' if line==0 else '28 May 2024')
        label(18,y+124,'10 km square',14)
        native = load('case',key,sources)
        archive = load('cog',key,cogs)
        with np.load(old.DATA/(key+'.npz')) as b, np.load(old.DATA/(key+'-dea.npz')) as ref:
            v,s = b['valid'],b['scl']
            wet,dry = classes(ref['grid'],v)['interior']
            g,n,m = [b[k] for k in BANDS]
        lost = wet[v] & s & (g<=n) & (g<=m)
        for i,stage in enumerate(('toa','surface','archive','used')):
            if i<2:
                prefix = 'l1c' if i==0 else 'l2a'
                a,b,c = [on_grid(native[prefix+k]-1000,-1000)[v] for k in BANDS]
            elif i==2:
                a,b,c = [on_grid(archive[k],0)[v] for k in BANDS]
            else:
                a,b,c = g,n,m
            mask = np.zeros_like(v)
            mask[v] = lost & (a<=b) & (a<=c)
            count = int(mask.sum())
            if count!=report[key]['lost'][stage]['rejected']:
                raise ValueError(stage)
            rgb = np.full((500,500,3),255,dtype='uint8')
            rgb[wet],rgb[dry],rgb[mask] = (41,96,137),(213,222,221),(255,129,46)
            buf = BytesIO()
            Image.fromarray(rgb).save(buf,format='PNG')
            data = b64encode(buf.getvalue()).decode()
            x = 293+i*242
            svg.append(f'<image x="{x-103}" y="{y}" width="206" height="206" href="data:image/png;base64,{data}"/>')
            label(x,y+227,f'{count:,} pixels',16,600,'middle')
    label(18,615,'Modified Copernicus Sentinel data (2024) and DEA Water Observations, Geoscience Australia, CC BY 4.0. Same buffered sample in each column.',13)
    (folder/'stages.svg').write_text('\n'.join(svg+['</g></svg>','']))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    render(p.parse_args().folder)
