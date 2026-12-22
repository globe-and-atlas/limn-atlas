"""Render the changes in clear, buffered areas of three illustrative image pairs."""
import argparse
from base64 import b64encode
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from score_water_date import OUT, DATA, classes, inspect, replay, verify


def raster(name,item):
    v,n,m,_ = inspect(name,item,DATA)
    with np.load(DATA/(name+'.npz')) as z, np.load(DATA/(name+'-dea.npz')) as ref:
        wet,dry = classes(ref['grid'],v)['interior']
        old = np.zeros_like(v)
        old[v] = z['scl']
        new = old.copy()
        new[v] &= n|m
    valid = wet|dry
    dropped = old & ~new
    # Code the evaluation grid directly. No interpolation or smoothing.
    code = np.zeros_like(v,dtype='uint8')
    code[dry] = 1
    code[wet] = 2
    code[wet & dropped] = 3
    code[dry & dropped] = 4
    colors = np.array([[255,255,255],[218,225,222],[47,98,134],
                       [255,129,58],[64,46,118]],dtype='uint8')
    assert np.array_equal(valid,code>0)
    buf = BytesIO()
    Image.fromarray(colors[code]).save(buf,format='PNG')
    return b64encode(buf.getvalue()).decode(),int((code==3).sum()),int((code==4).sum())


def render(path):
    inv = verify()
    rows = {r['scene']:r for r in replay()[0] if r['region']=='interior'}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1290" height="626" viewBox="0 0 1290 626" role="img" aria-labelledby="title">',
           '<title id="title">Sentinel-2 water pixels removed by unconditional correction compared with Landsat</title>',
           '<rect width="1290" height="626" fill="#f7f8f6"/>',
           '<g font-family="system-ui,sans-serif" fill="#16344a">']
    def label(x,y,t,size=16,weight=400,color='#16344a'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{t}</text>')
    label(26,41,'What unconditional correction removed',29,700)
    label(26,72,'Landsat reference  /  10 km squares  /  North up  /  White areas excluded, including a 40 m shoreline buffer',17)
    for x,color,key in [(26,'#2f6286','Wet'),(120,'#dae1de','Dry'),(208,'#ff813a','Removed where Landsat saw water'),
                        (620,'#402e76','Removed where Landsat saw dry land')]:
        svg.append(f'<rect x="{x}" y="91" width="16" height="16" fill="{color}"/>')
        label(x+23,105,key)
    for i,name in enumerate(['W08-H2','W09-H1','W11-H2']):
        x = 26+418*i
        row = rows[name]
        data,wet,dry = raster(name,inv['scenes'][name])
        if (wet,dry)!=(row['scl_hits']-row['always_hits'],row['scl_alarms']-row['always_alarms']):
            raise ValueError(name)
        label(x,149,row['site'],20,650)
        label(x+280,149,row['sentinel'][:10],15)
        svg.append(f'<image x="{x}" y="163" width="390" height="390" href="data:image/png;base64,{data}"/>')
        label(x,583,f'{wet:,} wet  /  {dry:,} dry pixels removed',17,600)
    label(26,612,'Modified Copernicus Sentinel data (2024) and DEA Water Observations (Landsat), Geoscience Australia, CC BY 4.0',13)
    path.write_text('\n'.join(svg+['</g></svg>','']))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    render(p.parse_args().folder/'changes.svg')
