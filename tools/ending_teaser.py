"""Localized horizontal text blocks for the two-Earths teaser (PS3 only).

ScAnime_YOKOKU_2=325 resolves to EFF member326 (member0 is shared).
The original composes two vertical columns from individual glyph quads.
Each English block inherits the first glyph's frame presence and vertex
colours. Other glyphs become transparent; frame tables, events and audio are
unchanged. Horizontal blocks intentionally replace the per-letter wobble.
"""
import hashlib
import struct
from PIL import Image, ImageDraw, ImageFont
import localization
from scenario_title import paint_rect

MEMBER = 326
GTF = 0x66e80
SOURCE_HASH = '19acd8e936f1560f6c84e740e26a8c24f7bc6457cf08f0018bdb87de625cc398'
SIZE = (1408, 528)
MESSAGES = ('ui.ending_teaser:planets', 'ui.ending_teaser:fate')
ANCHORS = ((864, 96, 96, 96), (1504, 96, 96, 96))  # ア and 二


def quads(blob):
    result = []
    for p in range(40, GTF-16, 2):
        z,x,y,w,h,flags,mode,tex = struct.unpack_from('>8H', blob, p)
        if z or flags != 0x5000 or mode not in (0x101,0x201) or tex != 0:
            continue
        if not (0 < w <= 1600 and 0 < h <= 528 and x+w <= 1600 and y+h <= 528):
            continue
        result.append((p, (x,y,w,h)))
    return result


def audit_source(blob):
    assert hashlib.sha256(blob).hexdigest() == SOURCE_HASH, 'Teaser source changed'
    assert blob[GTF:GTF+4] == b'\x02\x02\0\0'
    assert struct.unpack_from('>I',blob,GTF+8)[0] == 2
    q = GTF+12+36
    assert blob[q+12] == 0xa5 and struct.unpack_from('>HH',blob,q+20) == SIZE
    found = quads(blob)
    assert len(found) == 7286, len(found)
    assert [sum(uv == a for _,uv in found) for a in ANCHORS] == [432,231]
    return found


def lettering(font_path):
    tile = Image.new('RGBA', SIZE)
    font = ImageFont.truetype(str(font_path), 68)
    for part, mid in enumerate(MESSAGES):
        lines = localization.message(mid).splitlines()
        assert len(lines) == 2 and all(line.isascii() for line in lines), mid
        for row, line in enumerate(lines):
            l,t,r,b = font.getbbox(line)
            assert r-l <= 1328 and b-t <= 90, mid
            ImageDraw.Draw(tile).text(((SIZE[0]-(r-l))//2-l,
                                      part*264+42+row*96-t), line,
                                     font=font, fill='white')
    return tile


def apply(blob, font_path):
    found = audit_source(blob)
    out = bytearray(blob)
    paint_rect(out,GTF,1,(0,0,*SIZE),lettering(font_path))
    for p,uv in found:
        if uv in ANCHORS:
            part = ANCHORS.index(uv)
            top = -170+part*220
            struct.pack_into('>8h',out,p-16,-560,top,560,top,-560,top+210,560,top+210)
            struct.pack_into('>4H',out,p+2,0,part*264,1408,264)
            struct.pack_into('>H',out,p+14,1)
        else:
            out[p-40:p-24] = bytes(16)  # vertex colours; no remaining JP glyphs
    return bytes(out)


def verify(original, built, font_path):
    found = audit_source(original)
    assert built == apply(original,font_path) and len(built) == len(original)
    restored = bytearray(built)
    q = GTF+12+36
    off,size = struct.unpack_from('>II',original,q+4)
    restored[GTF+off:GTF+off+size] = original[GTF+off:GTF+off+size]
    for p,uv in found:
        if uv in ANCHORS:
            # Original timing, presence and colours retained for each block.
            assert built[p-40:p-16] == original[p-40:p-16]
            for start,end in ((p-16,p),(p+2,p+10),(p+14,p+16)):
                restored[start:end] = original[start:end]
        else:
            assert built[p-40:p-24] == bytes(16)
            restored[p-40:p-24] = original[p-40:p-24]
    assert restored == original, 'Teaser edit outside selected quads and atlas'
    print('PASS: two English teaser blocks; anchor fades, frame tables and other textures preserved.')
