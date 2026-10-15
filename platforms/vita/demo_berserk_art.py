"""Native P8 demo series titles and Berserk lettering; shared PS3 wording.

All 24 native series-title slots were visually matched to the shared message
order. Repaint only native pixel indices; preserve palettes, UVs and timing.
"""
import struct
from category_port import require,digest
from scene_art import Page,verify_mask
from prepare_vwf import FONT
import demo_series_titles as demo
import berserk_banner as berserk

DEMO_ARCHIVE='DATA/BTLC/OP.cpk'
DEMO_SHA=(
    'a79074bc10c2ff80b1d7222b0a8026a8d2d88ddc60d2f581cfad0f9a6fb371d7',
    'f80436bb7b84d63975f7b6d7507555c2ee063dcd8f43dff70aea7c088c371364',
    '5a18a7ae2dc18251c41a8b09f87566646e59630c83d0eb1d68ed560459a9c6fd',
    'b89139b9fdc939e5917f1e6e2920701282826182f115f360544ff4b2f50755ec',
)
BERSERK_ARCHIVE='DATA/anime/effvita.cpk'
BERSERK_SHA='99654422bbf871612aecacefb598efa49c66ccba6ab31c54e39dd26f30f46f86'
BERSERK_GXT=0x7dd80


def demo_apply(raw,member):
    require(0<=member<4 and digest(raw)==DEMO_SHA[member],'Native demo title source changed')
    require(struct.unpack_from('<I',raw,0x68)[0]==6,'Demo texture count changed')
    out=bytearray(raw);allowed=set()
    for texture in range(6):
        page=Page(raw,0x60,texture)
        require((page.w,page.h,page.kind)==(1280,64,0x60000000),'Demo texture layout changed')
        page.paint(out,(0,0,1280,64),demo.tile(member,texture),allowed)
    verify_mask(raw,bytes(out),allowed)
    return bytes(out),dict(member=member,titles=6,source_sha256=digest(raw),sha256=digest(out),
                           palettes_and_animation_preserved=True,runtime_tested=False)


def berserk_apply(raw):
    require(digest(raw)==BERSERK_SHA,'Native Berserk source changed')
    require(struct.unpack_from('<I',raw,BERSERK_GXT+8)[0]==8,'Berserk texture count changed')
    page=Page(raw,BERSERK_GXT,0)
    require((page.w,page.h,page.kind)==(512,128,0),'Berserk texture layout changed')
    for uv in ((0,8,512,32),(0,40,512,40)):
        # Native P8 draw commands use flag 0x1a (not PS3 ARGB's flag).
        key=struct.pack('<7H',0,*uv,0x1a,0x101)+b'\0\0'
        require(raw[:BERSERK_GXT].count(key)==141,'Native Berserk UV inventory changed')
    out=bytearray(raw);allowed=set()
    tile=berserk.lettering(str(FONT))
    page.paint(out,(0,8,512,72),tile,allowed)
    # This cut-in also uses additive/tinted layers. Preserve transparent
    # black RGB, not an equally transparent white palette entry selected by
    # premultiplied-distance ties (ordinary alpha blending hides the error).
    require((0,0,0,0) in page.palette,'Berserk has no transparent-black cell')
    clear=page.palette.index((0,0,0,0))
    for y in range(72):
        for x in range(512):
            if tile.getpixel((x,y))[3]==0:out[page.address(x,y+8)]=clear
    verify_mask(raw,bytes(out),allowed)
    return bytes(out),dict(member=307,source_sha256=digest(raw),sha256=digest(out),
                           palettes_uvs_timing_and_wave_preserved=True,runtime_tested=False)


def prepare(port):
    archive=port.cpk(DEMO_ARCHIVE)
    require(len(archive.files)==4 and {e['id'] for e in archive.files}==set(range(4)),
            'Native demo member inventory changed')
    audits=[]
    for entry in archive.files:
        changed,audit=demo_apply(archive.read(entry),entry['id'])
        port.emit(DEMO_ARCHIVE,entry['id'],changed);audits.append(audit)
    archive=port.cpk(BERSERK_ARCHIVE)
    raw=archive.read(next(e for e in archive.files if e['id']==307))
    changed,cutin=berserk_apply(raw);port.emit(BERSERK_ARCHIVE,307,changed)
    return dict(status='native_demo_berserk_candidate',demo=audits,berserk=cutin,issues=[])
