"""PS3 Bonus Scenario menu: source-bound text, short transport keys, VWF titles.

The native constructor (0x13d1f8) copies the summary and appends rewards into
256 bytes. Never put expanded English in that buffer. Two short marker lines
retain its line count; a draw hook expands the complete composed synopsis.
Only the 25 distinct summaries in the 31-entry DLC menu table are touched.
"""
import struct
from functools import lru_cache
from pathlib import Path

import aiddata
import digraph as dg
import localization
import terms
from intermission_layout import text, ink

GROUP = 'bonus_scenario_menu'
TABLE = 0x84f6a4  # file offset, 40-byte native records
FORMAT_OFFSET = 0x6e2ea8
FORMAT_POINTER = 0x7c7f60


@lru_cache(maxsize=1)
def sources():
    original = Path('work/EBOOT_dec.elf').read_bytes()
    result = {}
    for n in range(31):
        at = TABLE + n * 40
        ident, title = struct.unpack_from('>II', original, at)
        off = struct.unpack_from('>I', original, at + 32)[0] - 0x10000
        def string(va):
            start = va - 0x10000
            return original[start:original.index(b'\0', start)].decode('cp932')
        assert string(ident) == '%04d' % (301 + n)
        jp = string(off + 0x10000)
        row = result.setdefault(off, dict(source=jp, pointers=[], titles=[]))
        row['pointers'].append(at + 32)
        row['titles'].append((title, string(title)))
    assert len(result) == 25
    return result


def rows():
    cat = localization.english()
    index = terms.index(cat.legacy('analysis/glossary.json'))
    for mid, d in cat.document('localization/messages/' + GROUP + '.json')['messages'].items():
        yield mid, d, terms.expand(cat.text(mid), index)


def marker(number, line):
    # Different namespace from the Dxxx narration keys.
    return ('M%02X%d' % (number, line)).translate(str.maketrans(
        'M0123456789ABCDEF', 'Ｍ０１２３４５６７８９ＡＢＣＤＥＦ'))


def summaries():
    translations = {int(d['context']['offset'], 16): (mid, d, en)
                    for mid, d, en in rows() if d['context']['role'] == 'summary'}
    assert set(translations) == set(sources()), 'DLC summary coverage changed'
    for n, (off, native) in enumerate(sorted(sources().items())):
        mid, d, en = translations[off]
        assert d['source'] == native['source'], mid
        assert d['context']['pointers'] == [hex(p) for p in native['pointers']], mid
        lines = en.split('\n')
        assert len(lines) == len(native['source'].split('\n')), mid
        yield mid, off, native, [(marker(n, i), line) for i, line in enumerate(lines)]


def hooks():
    """The native constructor appends LF + reward to the complete summary.

    Per-line hooks cannot match that buffer. Expand only the complete
    LF-terminated marker pair at draw time, in the existing
    4 KiB hook scratch area; leave the native 256-byte buffer/reward untouched.
    Store the English once, not duplicate whole and per-line entries: the
    translation extension must retain its existing hardware allocation.
    """
    result = {}
    for _, _, _, lines in summaries():
        key = '\n'.join(k for k, _ in lines)
        english = '\n'.join(en for _, en in lines)
        result[key + '\n'] = english + '\n'
    return result


def titles():
    cat = localization.english()
    definitions = cat.document('localization/messages/scenario_titles.json')['messages']
    translated = {d['source']: cat.text(mid) for mid, d in definitions.items()}
    original = Path('work/EBOOT_dec.elf').read_bytes()
    for mid, d, en in rows():
        if d['context']['role'] != 'title':
            continue
        off = int(d['context']['offset'], 16)
        raw = d['source'].encode('cp932') + b'\0'
        assert original[off:off+len(raw)] == raw, mid
        translated[d['source']] = en
    result = []
    for native in sources().values():
        for va, jp in native['titles']:
            assert jp in translated, 'Untranslated bonus-menu title: ' + jp
            result.append((va, jp, translated[jp]))
    assert len(result) == 31
    return tuple(result)


def patch_elf(blob, mapping, cursor):
    import eboot
    out = bytearray(blob)
    for mid, off, native, lines in summaries():
        old = native['source'].encode('cp932') + b'\0'
        assert blob[off:off+len(old)] == old, mid
        for p in native['pointers']:
            assert struct.unpack_from('>I', blob, p)[0] == off + 0x10000, mid
        raw = '\n'.join(key for key, _ in lines).encode('cp932') + b'\0'
        assert len(raw) <= len(old), mid
        out[off:off+len(raw)] = raw
    # The locked-status snprintf at 0x13d080 has a 32-byte destination. Keep %d,
    # relocate the format rather than overflowing the original 16-byte slot.
    old = '第%d話クリア後'.encode('cp932') + b'\0'
    assert blob[FORMAT_OFFSET:FORMAT_OFFSET+len(old)] == old
    assert struct.unpack_from('>I', blob, FORMAT_POINTER)[0] == FORMAT_OFFSET + 0x10000
    fmt = localization.message(GROUP + ':unlock_format')
    assert fmt.count('%d') == 1
    raw = b'%d'.join(dg.encode_mixed(part, mapping) for part in fmt.split('%d')) + b'\0'
    assert len(raw) + 8 < 32
    segs = eboot._segments(out)
    va, cursor = eboot.intern_text(out, segs, raw, cursor,
        eboot._off(segs, eboot.EXT_VA) + eboot.EXT_SIZE)
    struct.pack_into('>I', out, FORMAT_POINTER, va)
    return bytes(out), cursor


def apply_ui(blob, mapping, widths, pristine):
    out = bytearray(blob)
    allowed = set()
    for mid, d, en in rows():
        c = d['context']
        if 'widget' not in c:
            continue
        r = int(c['widget'], 16)
        assert text(pristine, r) == d['source'].encode('cp932'), mid
        raw = dg.encode_mixed(en, mapping, newline=b'\n') + b'\0'
        p = (len(out) + 3) & ~3
        out += bytes(p-len(out)) + raw
        struct.pack_into('>I', out, r, p-aiddata.STR_BASE)
        allowed.update(range(r, r+4))
        if c.get('badge_center') is not None:
            # Preserve the original badge's local horizontal center; combine
            # Download + Done into one vertically centered 16px caption.
            struct.pack_into('>f', out, r+4,
                (c['badge_center'] - ink(en, mapping, widths, 16)/2) / 640)
            struct.pack_into('>f', out, r+8, 10/360)
            allowed.update(range(r+4, r+12))
    assert all(a == b or i in allowed for i, (a,b) in enumerate(zip(blob,out)))
    check_ui(out, mapping, widths)
    return bytes(out)


def check_ui(blob, mapping, widths):
    for mid, d, en in rows():
        c = d['context']
        if 'widget' not in c:
            continue
        r = int(c['widget'], 16)
        assert text(blob,r) == dg.encode_mixed(en,mapping,newline=b'\n'), mid
        for line in en.split('\n'):
            assert ink(line,mapping,widths,c['size']) <= c['budget'], (mid,line)
        if c.get('badge_center') is not None:
            x,y = struct.unpack_from('>ff',blob,r+4)
            assert abs(x*640 + ink(en,mapping,widths,16)/2-c['badge_center']) < .001
            assert abs(y*360-10) < .001


def check_elf(blob, mapping, widths):
    import eboot
    entries, prefix_entries = {}, {}
    segs = eboot._segments(blob)
    at = eboot._off(segs, eboot.NAME_TBL)
    while True:
        jp,en = struct.unpack_from('>II',blob,at)
        if not jp:
            break
        if not en & 0xc0000000:
            entries[bytes(eboot._cstr(blob,eboot._off(segs,jp)))] = bytes(
                eboot._cstr(blob,eboot._off(segs,en)))
        elif (en & 0xc0000000) == 0x80000000:
            prefix_entries[bytes(eboot._cstr(blob,eboot._off(segs,jp)))] = bytes(
                eboot._cstr(blob,eboot._off(segs,en & 0x3fffffff)))
        at += 8
    for mid, off, native, lines in summaries():
        raw = '\n'.join(key for key,_ in lines).encode('cp932')
        assert eboot._cstr(blob,off) == raw, mid
        assert len(raw)+1 < 256
        for p in native['pointers']:
            assert struct.unpack_from('>I',blob,p)[0] == off+0x10000, mid
        for key,en in lines:
            assert ink(en,mapping,widths,28) <= 975, (mid,en)
    for key, en in hooks().items():
        encoded = dg.encode_mixed(en, mapping, newline=b'\n')
        assert prefix_entries[key.encode('cp932')] == encoded, key
        assert len(encoded) + 256 < 4096, 'Expanded synopsis exceeds hook scratch'
    for _, jp, en in titles():
        assert entries[jp.encode('cp932')] == dg.encode_mixed(en, mapping), jp
        assert ink(en, mapping, widths, 28) <= 620, jp
    fmt = localization.message(GROUP+':unlock_format')
    target = struct.unpack_from('>I',blob,FORMAT_POINTER)[0]
    expected = b'%d'.join(dg.encode_mixed(part,mapping) for part in fmt.split('%d'))
    assert eboot._cstr(blob,eboot._off(segs,target)) == expected
    assert ink(fmt.replace('%d','60'),mapping,widths,25) < 200
    print('PASS: 31 DLC titles, 25 composed summaries, native buffers and rewards.')
