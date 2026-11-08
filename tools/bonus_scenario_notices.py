"""Bonus Scenario rules and DLC lifecycle notices, with separate renderers.

The four-line Report uses CP932 draw-time hooks and live-width centering.
The other eleven messages reach the platform dialog wrapper (0x338d14),
directly as UTF-8 or through its CP932-to-UTF-8 conversion. They must contain
ordinary ASCII, NEVER the game's private Unicode or digraph font codes.
"""
import re
import struct
from pathlib import Path

import localization

GROUP = 'bonus_scenario_notices'
OFFSETS = (0x6e5788, 0x6e45d0, 0x6e4700, 0x6e4758, 0x6e47e8,
           0x6e4848, 0x6e48d8, 0x6e4908, 0x6ec4d0, 0x6ec500,
           0x713148, 0x713178)


def rows():
    cat = localization.english()
    definitions = cat.document('localization/messages/' + GROUP + '.json')['messages']
    return [(mid, d, cat.text(mid)) for mid, d in definitions.items()]


def hooks():
    result = {}
    for mid, d, en in rows():
        if d['context']['role'] != 'report':
            continue
        jp_lines, en_lines = d['source'].split('\n'), en.split('\n')
        assert len(jp_lines) == len(en_lines) == 4, mid
        result.update(zip(jp_lines, en_lines))
    return result


def source_inventory(blob):
    import eboot
    segs = eboot._segments(blob)
    data = segs[1]
    assert tuple(int(d['context']['offset'], 16) for _, d, _ in rows()) == OFFSETS
    # All aligned native references, including TOC and save-error descriptors.
    references = {o: [] for o in OFFSETS}
    for p in range(data['off'], data['off'] + data['filesz'], 4):
        target = struct.unpack_from('>I', blob, p)[0] - 0x10000
        if target in references:
            references[target].append(p)
    for mid, d, en in rows():
        c = d['context']; off = int(c['offset'], 16); end = int(c['slot_end'], 16)
        raw = d['source'].encode(c['encoding']) + b'\0'
        assert blob[off:off+len(raw)] == raw, mid
        assert not any(blob[off+len(raw):end]), mid
        assert blob[end] != 0, mid
        assert references[off] == [int(p, 16) for p in c['pointers']], mid
        assert en.count('\n') == d['source'].count('\n'), mid
        assert re.findall(r'%[a-z]', en) == re.findall(r'%[a-z]', d['source']), mid
        assert all(ch == '\n' or 32 <= ord(ch) < 127 for ch in en), mid
    # Native rule report and dialog calls: keep rendering and decision logic.
    # Report -> 0x13856c. UTF-8 menu dialogs -> 0x338d14. Format buffer 0x200.
    assert blob[0x153a48:0x153a4c] == bytes.fromhex('4bfd4b25')
    assert blob[0x13008c:0x130090] == bytes.fromhex('481f8c89')
    assert blob[0x13015c:0x130160] == bytes.fromhex('38800200')
    # Load-error helper and save-error descriptor table use the same wrapper.
    assert blob[0x16ba78:0x16ba7c] == bytes.fromhex('481bd585')
    assert blob[0x32c200:0x32c204] == bytes.fromhex('4bffcb15')
    # System wrapper passes the normal text buffer to the platform import.
    assert blob[0x328fa8:0x328fbc] == bytes.fromhex(
        '389e027838c0000038e00000482de369e8410028')
    return len(OFFSETS)


def patch(elf, cursor):
    import eboot
    source_inventory(elf)
    out = bytearray(elf); segs = eboot._segments(out)
    limit = eboot._off(segs, eboot.EXT_VA) + eboot.EXT_SIZE
    placed = {}
    for mid, d, en in rows():
        c = d['context']
        if c['role'] == 'report':
            continue  # Preserve original text for the four exact draw hooks.
        off = int(c['offset'], 16); end = int(c['slot_end'], 16)
        raw = en.encode('ascii') + b'\0'
        if len(raw) <= end - off:
            out[off:end] = raw + bytes(end - off - len(raw))
        else:
            # The CP932 access-error slot is two bytes too small. Relocate
            # it in the existing bounded extension; never truncate it or
            # spill into the next native message.
            if raw not in placed:
                placed[raw], cursor = eboot.intern_text(out, segs, raw, cursor, limit)
            for pointer in c['pointers']:
                struct.pack_into('>I', out, int(pointer, 16), placed[raw])
    return bytes(out), cursor


def check(blob, mapping, widths):
    import eboot
    from intermission_layout import ink
    source = Path('work/EBOOT_dec.elf').read_bytes()
    source_inventory(source)
    segs = eboot._segments(blob)
    entries = {}; at = eboot._off(segs, eboot.NAME_TBL)
    while True:
        key, value = struct.unpack_from('>II', blob, at)
        if not key: break
        entries[bytes(eboot._cstr(blob, eboot._off(segs, key)))] = (
            value >> 30, bytes(eboot._cstr(blob, eboot._off(segs, value & 0x3fffffff))))
        at += 8
    for jp, en in hooks().items():
        assert entries[jp.encode('cp932')] == (0, eboot._encode_marked(en, mapping)), jp
        assert ink(en, mapping, widths, 28) <= 1000, en
    for mid, d, en in rows():
        c = d['context']; off = int(c['offset'], 16)
        if c['role'] == 'report':
            raw = d['source'].encode('cp932') + b'\0'
            assert blob[off:off+len(raw)] == raw
            for pointer in c['pointers']:
                assert struct.unpack_from('>I', blob, int(pointer, 16))[0] == off + 0x10000
        else:
            for pointer in c['pointers']:
                target = struct.unpack_from('>I', blob, int(pointer, 16))[0]
                assert eboot._cstr(blob, eboot._off(segs, target)) == en.encode('ascii'), mid
            # The dialog wrapper copies at most 511 bytes plus its NUL.
            for number in (-32768, 1, 9, 56, 32767):
                rendered = en % number if '%d' in en else en
                assert len(rendered.encode('utf8')) + 1 <= 512, mid
    print('PASS: four centered Bonus Scenario rule lines and eleven plain-text system notices; source, pointers and format buffers.')
