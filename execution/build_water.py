"""Rebuild water guide scores and classified previews from frozen inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from replay_atlas import DOCS, INPUTS, ROOT, verify_inputs
from score_reference_maps import ASSETS, auc, check_bands

DATA = ROOT / "evidence/water"
OUT = ROOT / "docs/water"


def classify(b: dict) -> dict:
    g, r, n, s = (b[k] for k in ("B03", "B04", "B08", "B11"))
    if any(not np.isfinite(x).all() or (x <= 0).any() for x in (g, r, n, s)):
        raise ValueError("Invalid reflectance")
    # Equal integer sums must remain ties, even after float32 conversion.
    green, red, nir, swir = [np.rint(x.astype("float64")*10000) for x in (g,r,n,s)]
    return {"NDWI": ((g-n)/(g+n+.001), g > n),
            "MNDWI": ((g-s)/(g+s+.001), g > s),
            "WRI": ((green+red)/(nir+swir), green+red > nir+swir)}


def evaluate(values, positive, water):
    if not water.any() or water.all():
        raise ValueError("Missing class")
    return dict(hit=int(positive[water].sum()), falseAlarm=int(positive[~water].sum()),
                auc=auc(values[water], values[~water]))


def capture(archive, out, name, scene, mask):
    with np.load(archive / (name+".npz")) as z:
        b = {k:z[k] for k in ASSETS}
        check_bands(scene,b,z["used"].tolist())
    rgb = np.stack([b[k] for k in ("B04","B03","B02")],axis=-1)
    photo = Image.fromarray((np.clip(rgb*3.5,0,1)*255).astype("uint8"))
    photo.thumbnail((970,970),Image.Resampling.LANCZOS)
    photo.save(out / (name+".jpg"),quality=89)
    swir = b["B11"][mask]
    packed = (swir*10000).round().astype("uint16")
    if not np.array_equal(packed.astype("float32")/10000,swir):
        raise ValueError("Lossy conversion")
    np.savez_compressed(DATA/(name+".npz"), B11=packed)


def build(out: Path, archive: Path | None = None):
    verify_inputs(ROOT)
    out.mkdir(parents=True,exist_ok=True)
    scenes = json.loads((DOCS/"reference-scenes.json").read_text())["scenes"]
    with (DOCS/"reference-maps.csv").open() as f:
        controls = {r["site"]:r for r in csv.DictReader(f) if r["record"]=="MEPSI"}
    if archive:
        DATA.mkdir(exist_ok=True)
    else:
        hashes = json.loads((DATA/"hashes.json").read_text())
    records, digest = [], {}
    for i in range(3):
        name = f"mepsi-{i}"
        spec = scenes[name]
        ref = controls[spec["site"]]
        with np.load(INPUTS/"masks"/(name+".npz")) as z:
            water, land = z["target"], z["background"]
        mask = water | land
        if archive:
            capture(archive,out,name,spec,mask)
        path = DATA/(name+".npz")
        digest[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        if not archive and hashes[name]!=digest[name]:
            raise ValueError("Changed SWIR samples")
        with np.load(INPUTS/"bands"/path.name) as z, np.load(path) as extra:
            b = {k:z[k].astype("float32")/10000 for k in z.files}
            b["B11"] = extra["B11"].astype("float32")/10000
        target = water[mask]
        if ((water & land).any() or int(water.sum())!=int(ref["target_px"])
                or int(land.sum())!=int(ref["background_px"]) or ref["scene"]!=spec["ids"][0]):
            raise ValueError(name)
        scores = {}
        for key,(value,predicted) in classify(b).items():
            scores[key] = evaluate(value,predicted,target)
            pixels = np.zeros(mask.shape,dtype="uint8")
            pixels[mask] = 1 + 2*target.astype("uint8") + predicted
            image = Image.fromarray(pixels)
            image.putpalette([31,42,53, 65,85,95, 255,125,93, 255,207,93, 56,222,213])
            image.thumbnail((970,970),Image.Resampling.NEAREST)
            image.save(out/f"{name}-{key}.png",optimize=True)
        if round(scores["NDWI"]["auc"],3)!=float(ref["auc_rival"]):
            raise ValueError("NDWI mismatch")
        records.append(dict(id=name,site=spec["site"].replace(" (gallery)",""),tiles=spec["ids"],
                            water=int(water.sum()),land=int(land.sum()),scores=scores))
    if archive:
        (DATA/"hashes.json").write_text(json.dumps(digest,indent=2)+"\n")
    (out/"data.js").write_text("window.waterScenes = "+json.dumps(records,indent=2)+";\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=OUT)
    parser.add_argument("--capture",type=Path,help="Original private grid folder for initial import only")
    args=parser.parse_args()
    build(args.out,args.capture)
