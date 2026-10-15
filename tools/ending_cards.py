"""Remaining PS3 teaser cards, preserving frame tables and anchor fades.

The source is animated glyph quads, not dialogue. Each localized block uses
one verified source glyph's presence/colour; all other Japanese glyphs are
hidden. Horizontal English replaces individual-letter motion, as in member326.
"""
import hashlib
import struct
from PIL import Image, ImageDraw, ImageFont
import localization
from scenario_title import paint_rect

# member: GTF offset, source digest, number of glyph quads
SOURCES = {
    325: (0xfae50, '27b84a3bf79b36a8c363ca0071178280dc5de909d468738e14d4177adde0e989', 17498),
    327: (0x350a0, 'f45ad80e889bd94d42a680d1f30523f20ca6d5360b66991dceda229c89b9508d', 3680),
    328: (0x1e2630, 'f041b69dc9bce2ed47f48edb92b2050395f182a663d3d35a10df5d9388552864', 34410),
}
# id, (original texture, x, y, w, h), exact occurrence count, screen top
BLOCKS = {
    325: (
        ('preview', (0,192,0,192,192), 821, -66),
        ('prison', (0,384,0,96,96), 631, -130),
        ('emerges', (0,1248,0,96,96), 561, 0),
        ('another_earth', (0,1504,0,96,96), 501, 110),
        ('saga', (0,384,192,96,128), 303, -100),
        ('final_chapter', (0,608,320,128,128), 134, 40),
    ),
    327: (
        ('enemy', (1,0,0,64,64), 181, -155),
        ('identity', (1,640,0,64,64), 191, 65),
    ),
    328: (
        ('beyond', (1,0,160,96,96), 791, -150),
        ('doors', (1,0,256,96,96), 751, 30),
        ('title', (1,0,352,96,96), 481, -130),
        ('subtitle', (1,0,448,96,80), 1443, 30),
        ('myth', (1,288,448,64,80), 291, -150),
        ('humanity', (1,800,448,64,80), 216, 30),
    ),
}
SIZES = ((1600,448),(1408,528))


def quads(blob, member):
    result = []
    for p in range(40, SOURCES[member][0]-16, 2):
        z,x,y,w,h,flags,mode,tex = struct.unpack_from('>8H',blob,p)
        if z or flags != 0x5000 or mode not in (0x100,0x200,0x101,0x201) or tex > 1:
            continue
        tw,th = SIZES[tex]
        if 0 < w <= tw and 0 < h <= th and x+w <= tw and y+h <= th:
            result.append((p,(tex,x,y,w,h)))
    return result


def audit_source(blob, member):
    gtf,digest,count = SOURCES[member]
    assert hashlib.sha256(blob).hexdigest() == digest, 'Teaser card source changed'
    assert blob[gtf:gtf+4] == b'\x02\x02\0\0'
    assert struct.unpack_from('>I',blob,gtf+8)[0] == 2
    for texture,size in enumerate(SIZES):
        p=gtf+12+36*texture
        assert blob[p+12] == 0xa5 and struct.unpack_from('>HH',blob,p+20) == size
    found=quads(blob,member)
    assert len(found) == count, (member,len(found))
    for mid,anchor,expected,_ in BLOCKS[member]:
        assert sum(uv == anchor for _,uv in found) == expected, (member,mid)
    return found


def slot(index):
    # Four strips on atlas1, then two strips on atlas0. No new textures.
    return (1, (0,index*132,1408,132)) if index < 4 else (0,(0,(index-4)*132,1408,132))


def lettering(mid, font_path):
    text=localization.message('ui.ending_teaser:'+mid)
    lines=text.splitlines()
    assert 1 <= len(lines) <= 2 and all(s and s.isascii() for s in lines), mid
    font=ImageFont.truetype(str(font_path),52 if len(lines)==2 else 64)
    tile=Image.new('RGBA',(1408,132))
    draw=ImageDraw.Draw(tile)
    heights=[]
    for line in lines:
        l,t,r,b=font.getbbox(line)
        assert r-l <= 1328 and b-t <= 72, (mid,line)
        heights.append((l,t,r,b))
    y=(132-sum(b-t for l,t,r,b in heights)-12*(len(lines)-1))//2
    for line,(l,t,r,b) in zip(lines,heights):
        draw.text(((1408-(r-l))//2-l,y-t),line,font=font,fill='white')
        y += b-t+12
    return tile


def apply(blob,font_path,member):
    found=audit_source(blob,member)
    out=bytearray(blob)
    gtf=SOURCES[member][0]
    anchors={anchor:(i,top) for i,(_,anchor,_,top) in enumerate(BLOCKS[member])}
    for i,(mid,_,_,_) in enumerate(BLOCKS[member]):
        texture,rect=slot(i)
        paint_rect(out,gtf,texture,rect,lettering(mid,font_path))
    for p,uv in found:
        if uv in anchors:
            i,top=anchors[uv]
            texture,rect=slot(i)
            struct.pack_into('>8h',out,p-16,-560,top,560,top,-560,top+105,560,top+105)
            struct.pack_into('>4H',out,p+2,*rect)
            struct.pack_into('>H',out,p+14,texture)
        else:
            out[p-40:p-24]=bytes(16)
    return bytes(out)


def verify(original,built,font_path,member):
    found=audit_source(original,member)
    assert built == apply(original,font_path,member) and len(built)==len(original)
    restored=bytearray(built)
    gtf=SOURCES[member][0]
    for texture in range(2):
        off,size=struct.unpack_from('>II',original,gtf+12+36*texture+4)
        restored[gtf+off:gtf+off+size]=original[gtf+off:gtf+off+size]
    anchors={row[1] for row in BLOCKS[member]}
    for p,uv in found:
        if uv in anchors:
            assert built[p-40:p-16] == original[p-40:p-16]
            for lo,hi in ((p-16,p),(p+2,p+10),(p+14,p+16)):
                restored[lo:hi]=original[lo:hi]
        else:
            assert built[p-40:p-24] == bytes(16)
            restored[p-40:p-24]=original[p-40:p-24]
    assert restored == original, 'Edit outside teaser lettering/quads'
    print('PASS: teaser member %d; %d English blocks, source timing and anchor fades preserved.' %
          (member,len(BLOCKS[member])))
