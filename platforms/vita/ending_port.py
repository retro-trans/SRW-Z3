"""Vita staff-roll keys and teaser art; shared English, native byte guards.

This is an in-memory source adapter, not a build/install command. Credits
retain original CP932 bytes (including IBM aliases), scroll records and names.
Teaser blocks retain native anchor timing/fades, replacing per-letter motion
with the same horizontal presentation used by the PS3 localization.
"""
import struct

from category_port import require, digest, encoded
from scene_art import Page, verify_mask
from prepare_vwf import FONT
import ending_cast
import ending_cards
import ending_teaser

ARCHIVE = 'DATA/anime/effvita.cpk'
CREDIT_ARCHIVE = 'DATA/AIDDATA/AIDDataPack.cpk'
CREDIT_SHA = 'b64c4a8a7da85a8487f63f6db58e1345fcc81b3623f132f1891822ae4f6bd964'
SOURCES = {
    325: (0xfae50, '3a3276aba60047c48b7063dd05f10c7fecc5e374255634ca4751f36cb97a9081', 17498),
    326: (0x66e80, '1b2d42900be86770235e3dad8d6c04412f18c8cf8e2cbd12b985ae57d19c21d0', 7286),
    327: (0x350a0, '0dc6da43f476942c6886cbf18d9fcba80586c9e02283a47ecc1c4d54b9d98d0d', 3680),
    328: (0x1e2630, 'c287e838b854335e8f9287f2779a13d6c462ac4d7e3f9049d564d62930ab9679', 34410),
}


def credit_hooks(port):
    archive = port.cpk(CREDIT_ARCHIVE)
    raw = archive.read(next(e for e in archive.files if e['id'] == 16))
    require(digest(raw) == CREDIT_SHA and len(raw) == 20 + 802*110,
            'Native Vita credit grid changed')
    english = ending_cast.hooks()
    expected = dict(ending_cast.rows())
    result = {}
    count = 0
    for off in range(20, len(raw), 110):
        key = raw[off:off+80].split(b'\0')[0]
        jp = key.decode('cp932')
        if not jp.strip():
            require(off not in expected, 'Vita credit blank differs from shared source')
            continue
        require(expected.get(off) == jp, 'Vita credit differs from shared row')
        en = english[jp]
        require(sum(port.widths[c] for c in en)*40/32 <= 1100,
                'Vita credit exceeds safe screen width')
        result[key] = encoded(en, port.mapping)
        count += 1
    require(count == len(expected) == 646, 'Incomplete native credit inventory')
    return result, dict(rows=count, keys=len(result), source_sha256=CREDIT_SHA,
                        original_byte_keys=True, scroll_data_preserved=True,
                        runtime_tested=False)


def quads(raw, member):
    gxt, sha, count = SOURCES[member]
    require(digest(raw) == sha, 'Native Vita teaser source changed')
    pages = [Page(raw, gxt, t) for t in (0, 1)]
    require([(p.w, p.h) for p in pages] == [(1600,448), (1408,528)],
            'Native teaser atlas geometry changed')
    found = []
    for at in range(40, gxt-16, 2):
        z,x,y,w,h,flags,mode = struct.unpack_from('<7H', raw, at)
        tex = struct.unpack_from('>H', raw, at+14)[0]
        if z or flags != 10 or mode not in (1,2,257,258) or tex > 1:
            continue
        if 0 < w and 0 < h and x+w <= pages[tex].w and y+h <= pages[tex].h:
            found.append((at,(tex,x,y,w,h)))
    require(len(found) == count, 'Native teaser quad inventory changed')
    return found, pages


def apply(raw, member):
    found, pages = quads(raw, member)
    out = bytearray(raw)
    allowed = set()
    anchors = {}
    if member == 326:
        pages[1].paint(out, (0,0,1408,528), ending_teaser.lettering(FONT), allowed)
        for i, (uv, count) in enumerate(zip(ending_teaser.ANCHORS, (432,231))):
            anchors[(0,*uv)] = (1,(0,i*264,1408,264),-170+i*220,210,count)
    else:
        for i, (mid, uv, count, top) in enumerate(ending_cards.BLOCKS[member]):
            tex, rect = ending_cards.slot(i)
            pages[tex].paint(out, rect, ending_cards.lettering(mid,FONT), allowed)
            anchors[uv] = (tex,rect,top,105,count)
    for uv, (_,_,_,_,expected) in anchors.items():
        require(sum(v == uv for _,v in found) == expected, 'Native teaser anchor changed')
    for at, uv in found:
        if uv in anchors:
            tex,rect,top,height,_ = anchors[uv]
            edits = ((at-16,struct.pack('<8h',-560,top,560,top,-560,top+height,560,top+height)),
                     (at+2,struct.pack('<4H',*rect)), (at+14,struct.pack('>H',tex)))
        else:
            edits = ((at-40,bytes(16)),)
        for pos, payload in edits:
            out[pos:pos+len(payload)] = payload
            allowed.update(range(pos,pos+len(payload)))
    verify_mask(raw,bytes(out),allowed)
    return bytes(out), dict(member=member,blocks=len(anchors),quads=len(found),
        source_sha256=digest(raw),sha256=digest(out),
        native_palettes_and_frame_tables_preserved=True,runtime_tested=False)


def prepare(port):
    archive = port.cpk(ARCHIVE)
    audits = []
    for member in SOURCES:
        raw = archive.read(next(e for e in archive.files if e['id'] == member))
        changed, audit = apply(raw,member)
        port.emit(ARCHIVE,member,changed)
        audits.append(audit)
    return dict(status='native_ending_art_candidate',members=audits,issues=[])
