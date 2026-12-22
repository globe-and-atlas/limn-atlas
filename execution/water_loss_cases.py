"""Diagnose the two previously observed losses at three processing stages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

import numpy as np
from scipy.ndimage import distance_transform_edt

import water_date as old
from water_loss import OUT, DATA, w
from score_water_date import classes

CASES = {'W08-H2':'55/G/EN/2024/7/22/0','W09-H1':'56/H/KG/2024/5/28/0'}
BANDS = ['B03','B08','B11']


def acquire(root):
    import rasterio
    w.transfer.configure_remote()
    dest = OUT/'case-sources.json'
    if dest.exists():
        raise FileExistsError(dest)
    root.mkdir(exist_ok=True,parents=True)
    DATA.mkdir(exist_ok=True,parents=True)
    inv = old.verify()
    sources = {}
    jobs = []
    for key,tile in CASES.items():
        name = 'case-'+key
        spec = old.ROSTER[key[:3]]
        t = inv['scenes'][key]['trials'][-1]['s']
        scene = sources[key] = {}
        for level in ['l1c','l2a']:
            host = 'https://sentinel-s2-'+level+'.s3.eu-central-1.amazonaws.com/'
            base = host+'tiles/'+tile+'/'
            with urlopen(base+'tileInfo.json',timeout=45) as response:
                meta = json.load(response)
            if abs((datetime.fromisoformat(meta['timestamp'])-datetime.fromisoformat(t['time'])).total_seconds())>.002:
                raise ValueError('Wrong acquisition')
            product = host+meta['productPath']+'/metadata.xml'
            with urlopen(product,timeout=45) as response:
                xml = ET.fromstring(response.read())
            tag = 'BOA_' if level=='l2a' else ''
            offset = 'BOA_ADD_OFFSET' if level=='l2a' else 'RADIO_ADD_OFFSET'
            if int(xml.findtext('.//'+tag+'QUANTIFICATION_VALUE'))!=10000:
                raise ValueError('Scale')
            offsets = {int(x.attrib['band_id']):int(x.text) for x in xml.iter(offset)}
            if any(offsets[i]!=-1000 for i in (2,7,11)):
                raise ValueError('Unexpected offset')
            scene[level] = dict(time=meta['timestamp'],product=product,scale=10000,offset=-1000,base=base)
            for band in BANDS:
                prefix = ('R20m/' if band=='B11' else 'R10m/') if level=='l2a' else ''
                jobs.append((root/(name+'-'+level+band+'.npy'),base+prefix+band+'.jp2',spec,band))

    def read(job):
        path,url,spec,band = job
        if path.exists():
            return
        size = 500 if band=='B11' else 1000
        with rasterio.open('/vsicurl/'+url) as ds:
            win = ds.window(*spec['bounds'])
            if ds.crs.to_string()!=spec['crs'] or not np.allclose(
                    list(win.flatten()),[round(win.col_off),round(win.row_off),size,size],atol=1e-5,rtol=0):
                raise ValueError((url,win))
            values = ds.read(1,window=win)
            if values.shape!=(size,size) or values.dtype!=np.uint16:
                raise ValueError(path)
        np.save(path,values)
        print(path.name,flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(read,jobs))
    for key in CASES:
        name = 'case-'+key
        destgrid = DATA/(name+'.npz')
        np.savez_compressed(destgrid,**{level+band:np.load(root/(name+'-'+level+band+'.npy'))
                            for level in ['l1c','l2a'] for band in BANDS})
        sources[key]['digest'] = w.sha(destgrid)
    w.prior.write_json(dest,sources)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path,required=True)
    acquire(parser.parse_args().cache)
