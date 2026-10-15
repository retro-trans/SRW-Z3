"""Vita P8 battle action badges and nine-piece Maximum Break banner.

Native archive hash, atlas sizes and all nine native rectangles are checked
before reusing the shared PS3 lettering/layout algorithm. No executable or
texture bytes from PS3 are used.
"""
from category_port import require,digest
from scene_art import Page,verify_mask
from prepare_vwf import FONT
import maximum_break_art as shared

ARCHIVE='DATA/BTLC/CMN.cpk'
SOURCE_SHA='25eb2d86e24f52f91ccca8cfb5c52f1bae06fed9a11d51786eca1ab19dd6bbb6'
GXT=0x9de0


def apply(raw):
    require(digest(raw)==SOURCE_SHA,'Native battle atlas changed')
    banner=Page(raw,GXT,16);badge=Page(raw,GXT,6)
    require((banner.w,banner.h)==(1472,176) and (badge.w,badge.h)==(136,192),
            'Native battle banner dimensions changed')
    out=bytearray(raw);allowed=set()
    banner.paint(out,shared.RECTS[16],shared.banner(banner.image(),str(FONT)),allowed)
    badge.paint(out,shared.RECTS[6],shared.badge(badge.image(),str(FONT)),allowed)
    for index,rect,label,color in shared.ACTION_RECTS:
        Page(raw,GXT,index).paint(out,rect,shared.action_tile(rect,label,color,str(FONT)),allowed)
    # Native battle records are little-endian on both platforms. The helper
    # verifies all source bounds AND anchor coordinates before editing them.
    shared.patch_banner_pieces(out,str(FONT))
    for pos,_,_,_ in shared.BANNER_PIECES:
        allowed.update(range(pos,pos+16))
    verify_mask(raw,bytes(out),allowed)
    return bytes(out),dict(status='native_battle_art_candidate',source_sha256=SOURCE_SHA,
        sha256=digest(out),banner_pieces=9,action_surfaces=len(shared.ACTION_RECTS)+1,
        palettes_frames_and_other_pixels_preserved=True,runtime_tested=False,issues=[])


def prepare(port):
    archive=port.cpk(ARCHIVE)
    raw=archive.read(next(e for e in archive.files if e['id']==0))
    changed,audit=apply(raw);port.emit(ARCHIVE,0,changed)
    return audit
