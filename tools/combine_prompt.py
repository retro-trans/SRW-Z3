"""Source-bound combination confirmation; text only, no form-change mechanics."""
import struct

import localization
from intermission_layout import ink

BINDINGS = (
    ('ui_utf8:combine_start', 0x6e81d0, 0x7c657c),
    ('ui_utf8:form_change_no_return', 0x6e8160, 0x7c6570),
    ('ui_utf8:combine_confirm', 0x6e81f0, 0x7c6580),
)


def check_source(source):
    import eboot
    segs = eboot._segments(source)
    lo, hi = segs[1]['off'], segs[1]['off'] + segs[1]['filesz']
    for mid, va, ref in BINDINGS:
        jp = localization.english().definition(mid)['source'].encode('utf-8')
        assert eboot._cstr(source, eboot._off(segs, va)) == jp, mid
        key = struct.pack('>I', va)
        refs, pos = [], lo
        while True:
            pos = source.find(key, pos, hi)
            if pos < 0:
                break
            if pos % 4 == 0:
                refs.append(pos)
            pos += 1
        assert refs == [ref], ('Combination dialog source references changed', mid, refs)


def check(elf, mapping, widths):
    import eboot
    segs = eboot._segments(elf)
    table = eboot.unicode_table(elf, segs)
    for mid, _, ref in BINDINGS:
        en = localization.message(mid)
        assert en.isascii() and '\n' not in en, mid
        assert ink(en, mapping, widths, 31) <= 1080, mid
        va = struct.unpack_from('>I', elf, ref)[0]
        raw = ''.join(chr(eboot.VWF_CP_BASE + ord(c)) for c in en).encode('utf-8')
        assert eboot._cstr(elf, eboot._off(segs, va)) == raw, mid
        for ch in en:
            assert struct.unpack_from('>H', elf,
                table + 2 * (eboot.VWF_CP_BASE + ord(ch)))[0] == mapping[ch], mid
