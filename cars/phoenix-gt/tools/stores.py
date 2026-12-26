"""Prepare offline catalog artwork and check its fit against local store versions."""
import json
import re
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image
from identity import CAR, ROOT, check, key
from probe import PORTS
from render import load, render, unit

MODS = Path.home()/".local/share/PengVIn/mods"
OUT = ROOT/"showroom"
ANGLE = [.90,1,.31]


def palm_rows(script):
    if script.count("local cars={")!=1:
        raise ValueError("Expected one Palmshift catalog")
    block=script.split("local cars={",1)[1].split("\n}",1)[0].strip()
    rows={}
    for line in block.splitlines():
        line=line.strip()
        if not line.startswith("{") or not line.endswith("},"):
            raise ValueError("Unknown Palmshift row syntax")
        row=json.loads("["+line[1:-2]+"]")
        if len(row)!=10 or not isinstance(row[3],int) or row[4] in rows:
            raise ValueError("Malformed or duplicate Palmshift listing")
        rows[row[4]]=row
    return rows


def panda_rows(source):
    items={}
    seen=set()
    for line in source.splitlines():
        code,name=line.split("\t")
        code=int(code,16)
        if not 0<code<=0xffffffff or name in items or code in seen:
            raise ValueError("Malformed or duplicate PandaMart item")
        items[name]=code
        seen.add(code)
    return items


def palm_slot(count):
    sheet,index=divmod(count,25)
    row,column=divmod(index,5)
    return f"cars{sheet}.png",(384*column,216*row,384*(column+1),216*(row+1))


def check_slot(path,box):
    with Image.open(path) as sheet:
        if sheet.size!=(1920,1080) or sheet.format!="PNG":
            raise ValueError("Unexpected Palmshift atlas format")
        x,y,x2,y2=box
        if len(np.unique(np.asarray(sheet)[y:y2,x:x2].reshape(384*216,-1),axis=0))!=1:
            raise ValueError("Prospective Palmshift slot already has artwork")


def crops(script):
    # Reproduce the three source UV rectangles as floating point tile fractions.
    for piece in ("math.floor(idx/25)", "idx%5/5,math.floor(idx%25/5)/5",
                  "math.max(0,1-h*16/(9*w))*.098",
                  "u+.0006,v+.001+crop,u+.1994,v+.199-crop"):
        if piece not in script:
            raise ValueError("Palmshift photo math changed")
    sizes=re.findall(r"^\s*photo\([^\n]+,(\d+),(\d+)\)\s*$",script,re.M)
    if len(sizes)!=3:
        raise ValueError("Review Palmshift views")
    result={}
    for w,h in sizes:
        inset=(.001+max(0,1-int(h)*16/(9*int(w)))*.098)*5
        result[w+"x"+h]=[.003,round(inset,6),.997,round(1-inset,6)]
    return result


def references(mods=MODS, ports=PORTS):
    versions={name:tomllib.loads((mods/name/"mod.toml").read_text())["version"]
              for name in ("palmshift","pandamart")}
    if versions!={"palmshift":"0.1.1","pandamart":"7"}:
        raise ValueError("Review new store versions")
    script=(mods/"palmshift/scripts/palmshift_rt.luau").read_text()
    palm=palm_rows(script)
    panda=panda_rows((ports/"pandamart/port/apps/larp/src/vehicles.tsv").read_text())
    if (len(palm),len(panda))!=(155,147):
        raise ValueError("Store counts changed")
    vehicle=CAR["model"]
    if CAR["purchasable"] or CAR["traffic"]:
        raise ValueError("This tool only stages disabled listings")
    check({n:key(n) for n in palm.keys()|panda.keys()},vehicle)
    stock=CAR["stock_reference"]
    comparison=CAR["listing"]["comparison"]
    if panda[stock]!=0x6f433a91 or palm[stock][1]!=CAR["make"] or palm[stock][2]!=CAR["class"]:
        raise ValueError("Review stock identity")
    with Image.open(mods/"pandamart/catalog/vehicles"/f"{panda[stock]:08x}.png") as photo:
        if photo.size!=(640,360) or photo.mode!="RGB":
            raise ValueError("PandaMart photo format changed")
    sheet,box=palm_slot(len(palm))
    check_slot(mods/"palmshift/scripts/palmshift_photos"/sheet,box)
    return dict(version=CAR["package_version"],model=vehicle,model_id=f"0x{key(vehicle):016X}",
                phone_id=f"0x{key(vehicle)&0xffffffff:08X}",make=CAR["make"],
                label=f"'{CAR['year']%100:02} {CAR['name']} {CAR['trim']}",category=CAR["class"],
                price_proposal=CAR["listing"]["proposed_price"],preset=CAR["listing"]["preset"],
                source="offline GLB render",purchasable=False,traffic=False,
                requires=["independent model registration", "inventory specification and acquisition",
                          "measured performance and in-game photo", "shared ownership and checkout"],
                pandamart=dict(version=versions["pandamart"],catalog_source_rows=len(panda),
                               spec_item=None,photo_key=None,image_size=[640,360]),
                palmshift=dict(version=versions["palmshift"],installed_rows=len(palm),
                               proposed_row=len(palm)+1,sheet=sheet,box_px=list(box),
                               tile_size=[384,216],visible_regions=crops(script),
                               price_references={n:palm[n][3] for n in (stock,comparison)},
                               measured_specs=None,ratings=None))


def generate():
    record=references()
    preset=record["preset"]
    path=ROOT/"art"/f"{preset}.glb"
    doc,tri,_=load(path)
    info=doc["scenes"][0]["extras"]
    if info["model"]!=record["model"] or info["options"]!=CAR[preset]:
        raise ValueError("Wrong showroom car")
    # Check every projected vertex against the strictest store crop.
    view=unit(np.array(ANGLE))
    right=unit(np.cross([0,0,1],view))
    projected=tri@np.stack([right,-np.cross(view,right)],axis=1)
    dx,dy=np.ptp(projected,axis=(0,1))
    scale=min(.864*384/dx,.795*216/dy)
    x,y=scale*dx/768,scale*dy/432
    bounds=np.array([.5-x,.49-y,.5+x,.49+y])
    for crop in record["palmshift"]["visible_regions"].values():
        if min((bounds-crop)*[384,216,-384,-216])<3:
            raise ValueError("Palmshift crops the car")
    record["palmshift"]["projected_bounds"]=bounds.round(6).tolist()
    OUT.mkdir(exist_ok=True)
    for name,w,h in (("pandamart",640,360),("palmshift",384,216)):
        art=render(path,ANGLE,width=w,height=h)
        art.save(OUT/(name+".png"))
        if name=="pandamart":
            art.save(OUT/"pandamart.webp",lossless=True)
    (OUT/"listing.json").write_text(json.dumps(record,indent=2)+"\n")
    print("Prepared disabled listing and two photo sizes",OUT)


if __name__=="__main__":
    generate()
