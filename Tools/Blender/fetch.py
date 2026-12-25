"""Fetch the CC0 data for elin.py and cast.py. Already verified inputs are reused."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

work = Path(__file__).resolve().parents[2] / "work"
creator = "https://raw.githubusercontent.com/kblood/CharacterCreator/e41b9b4368fe923ea2d83e4e635b898ce233d815/output/"
mpfb = "https://raw.githubusercontent.com/makehumancommunity/mpfb2/30c159e4632ce72a6c0c6ec9650987cf432608cc/src/mpfb/data/"
data = work / "mpfb2-master/src/mpfb/data"
units = "targets/expression/units/caucasian/"


def fetch(url, local, digest):
    if local.is_file() and sha256(local.read_bytes()).hexdigest() == digest:
        return
    local.parent.mkdir(exist_ok=True, parents=True)
    with urlopen(url, timeout=60) as response:
        payload = response.read()
    if sha256(payload).hexdigest() != digest:
        raise ValueError(f"Unexpected data for {local.name}")
    local.write_bytes(payload)


for name, digest in {
    "base_body.glb": "78ea83dad424174bff8ea9fc58e860cdc386e97e7b3e92adcf603794f4e1e7c2",
    "clothing_hoodie.glb": "264ad136179ac35326a273116652cf44badc189f6c78f09d188ecda19b3fd969",
    "hair_ponytail01.glb": "944efb6fb4bc223017697d4838ba27ec95c58866f2c98eac661e32f50467ebed",
}.items():
    fetch(creator + name, work / name, digest)

# What the people of the second scene wear.
for name, digest in {
    "clothing_shirt.glb": "c3467876f712e63a901fa664b1d54eb0127c56d20888dbbb0a606973fd26e9cc",
    "clothing_jeans.glb": "dac0e90aba219415e895eed0e471c0a9aab6b53f8870be1f8dfd41cd89c25d11",
    "clothing_shoes.glb": "ea483876a6de5d51bf9fef16e1fd1e8957573398eab3321870d93af8c7dbc9a2",
    "clothing_tshirt.glb": "f77eaea89354ad57bcce48a877bec314e82d71de84700810e7c8290b20886063",
    "clothing_shorts.glb": "505d9a6ae140c16a8694d628e65ed7a681dc7410b08631212d6121d4b88d2dfe",
    "clothing_jacket.glb": "22c489abb90fa3af3381948a91016ae2fa5dc5ab1c1152721527ac74c70e9dbd",
    "hair_short02.glb": "eb341c197acf3948dac1f41f7722e9dad31018149541504a13ebcc8b6aa9d5aa",
    "hair_short04.glb": "ee2b27b2a004297ed5150edb7f6dc321e22cb87a30b5b7dcea582e1cf4789598",
    "hair_bob02.glb": "6fda507823964a160c7552a9a8c283d6770a2944f1e24795026e42ba989aec7d",
    "clothing.json": "dde281c9522ff0f3262abee58515ca67230b5c354baa988698b15879f113edbc",
    "asset_licenses.json": "b18bbc7f45fe7c28bcf3b119f44f7b8425d3b4c871f99c694b181b5603f4758e",
}.items():
    fetch(creator + name, work / "cast" / name, digest)

for path, digest in {
    "3dobjs/base.obj": "8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c",
    units + "eyebrows-left-inner-up.target.gz": "bcbc99d31303df7855734d74dde0c1625e3a301dcdd9392d6b407616fd7679a8",
    units + "eyebrows-right-inner-up.target.gz": "b5da946cba48308969c3f63a5d590e1ad5c0c47975b92f485b63526d42c2df92",
    units + "mouth-compression.target.gz": "c1dad4335810949a4591794023de4cf502a677c0aa59d40f7e70b99d4aac20c1",
    units + "mouth-depression.target.gz": "add8cc38bb25d257811476bf253052659ea7a52d6e03715a7a3da4ae5cc1316c",
    units + "mouth-elevation.target.gz": "c7698c8c82da348e8cace55aa991cf724d9123c92bedd3d6cf6174d72da88b81",
    units + "mouth-retraction.target.gz": "082173954f0ee4e40a878ebbd1a69d8037112bc50fc52e624ec677484c821ea7",
    units + "eye-left-slit.target.gz": "6dc3efbda318d639b8ca0d65e36aefd43b97db1f118b9272629598843479a9bb",
    units + "eye-right-slit.target.gz": "f6fd9c311c0537db93e745bce83f4ce3204431b2c3e4b39d4831213b05e1aa98",
    units + "eyebrows-left-down.target.gz": "f0cabdd8a225779806b8faabb1afcc4ee830a3eb3c6b1abe045d797328cff323",
    units + "eyebrows-right-down.target.gz": "ac4ad201d160f1eb7dc076e012bccd41e191d2886fc1b327c8409d8b77d63082",
    units + "mouth-open.target.gz": "dc1260a8728d93a9c52d6b35b5f55ad39ab8096090acd5ccad7f973c26e28818",
    units + "mouth-pursing.target.gz": "9a5968be7a322d01db28490667746e711ca05d679aeaf7273b25f71c89d1bd49",
}.items():
    fetch(mpfb + path, data / path, digest)
