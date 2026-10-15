"""Check the screenshot-reported labels without altering effect mechanics."""
import localization as _l10n
import struct
from pathlib import Path
from intermission_layout import ink

LABELS={'運動性▼':_l10n.literal('weapon_effect_labels.LABELS/0'),'バリア貫通':_l10n.literal('weapon_effect_labels.LABELS/1')}
SOURCE_OFFSETS={'運動性▼':0x6d5580,'バリア貫通':0x711588}
DISABLED_HELP_ID = 'ui_utf8:disabled_effect_help'
DISABLED_HELP_VA = 0x7204e0
DISABLED_HELP_REF = 0x858c14
HELP_BINDINGS = (
    ('ui_utf8:sp_down_effect_help', 0x720058, 0x858bf8),
    ('ui_utf8:mobility_down_effect_help', 0x7200f0, 0x858bfc),
    ('ui_utf8:focus_down_effect_help', 0x720198, 0x858c00),
    ('ui_utf8:armor_down_effect_help', 0x720228, 0x858c04),
    ('ui_utf8:stats_down_effect_help', 0x7202d0, 0x858c08),
    ('ui_utf8:en_down_effect_help', 0x7203a8, 0x858c0c),
    ('ui_utf8:sight_down_effect_help', 0x720438, 0x858c10),
    (DISABLED_HELP_ID, DISABLED_HELP_VA, DISABLED_HELP_REF),
    ('ui_utf8:barrier_pierce_effect_help', 0x7205d0, 0x858c18),
    ('ui_utf8:ignore_size_effect_help', 0x720618, 0x858c1c),
)


def check_help_source(source):
    """Pin the separate UTF-8 help table, not the CP932 effect-name table."""
    import eboot
    segs = eboot._segments(source)
    start = segs[1]['off']; end = start + segs[1]['filesz']
    refs = {va: [] for _, va, _ in HELP_BINDINGS}
    for p in range(start, end-3, 4):
        va = struct.unpack_from('>I', source, p)[0]
        if va in refs:
            refs[va].append(p)
    for mid, va, ref in HELP_BINDINGS:
        jp = _l10n.english().definition(mid)['source']
        off = eboot._off(segs, va)
        assert off is not None and eboot._cstr(source, off) == jp.encode('utf-8'), mid
        assert refs[va] == [ref], ('Weapon effect help table changed', mid, refs[va])


def check_help(elf, mapping, widths, bindings=HELP_BINDINGS):
    import eboot
    segs = eboot._segments(elf)
    table = eboot.unicode_table(elf, segs)
    for mid, _, ref in bindings:
        en = _l10n.message(mid)
        assert 1 <= len(en.splitlines()) <= 3, mid
        assert all(ink(line, mapping, widths, 28) <= 963 for line in en.splitlines()), mid
        va = struct.unpack_from('>I', elf, ref)[0]
        expected = ''.join(chr(eboot.VWF_CP_BASE+ord(c)) if ' ' <= c <= '~'
                           else c for c in en).encode('utf-8')
        off = eboot._off(segs, va)
        assert off is not None and eboot._cstr(elf, off) == expected, mid
        for ch in en:
            if ' ' <= ch <= '~':
                assert struct.unpack_from('>H', elf,
                    table+2*(eboot.VWF_CP_BASE+ord(ch)))[0] == mapping[ch], mid

def check(elf,hooks,mapping,widths):
    source=Path('work/EBOOT_dec.elf').read_bytes()
    check_help_source(source)
    check_help(elf, mapping, widths)
    for jp,en in LABELS.items():
        p=SOURCE_OFFSETS[jp];raw=jp.encode('cp932')+b'\0'
        assert source[p:p+len(raw)]==raw
        # Leave the Japanese table and neighboring stat/effect data intact.
        assert elf[p-1:p+len(raw)]==source[p-1:p+len(raw)]
        assert hooks[jp]==en
        assert ink(en,mapping,widths,31)<300,(en,ink(en,mapping,widths,31))
    print('PASS: Effect labels and all10 weapon-effect descriptions fit; source effect tables unchanged.')
