"""Measured centering for pilot-name widgets (Spirit card and battle preview).

The screenshot's Commander Tanaka is 16 translated cells. Native fixed-cell
centering at 25px starts at x=-32.5 despite the card center being x=167.5.
Use the existing guarded VWF center drawer; preserve the full canonical name.

The battle preview has the same problem: its four pilot-name templates
(0x9d914..0x9d974, placeholder ビッグボルフォッグ, the Lv/Foc row's own
style) reserved one full cell per letter, so a long English name such as
"Firebug Trooper" started far left and covered the "Foc 110" value. They
reference contiguous placeholder copies 0x4cc6..0x4d02 (every 0x14), so one
unsigned range test opts them in.
"""
import struct
from intermission_layout import text

ROW = 0xb9914
REFERENCE = 0x14bf2
STYLE = bytes.fromhex('1919171918190240')
# battle-preview pilot-name templates: row -> (reference, style)
BATTLE = {
    0x9d914: (0x4cc6, '2827171919192240'),
    0x9d934: (0x4cda, '2827171919191240'),
    0x9d954: (0x4cee, '2827171919193240'),
    0x9d974: (0x4d02, '2827171919194240'),
}
RUN = (0x4cc6, 0x4d02)


def check_ui(blob):
    assert struct.unpack_from('>I', blob, ROW)[0] == REFERENCE
    assert blob[ROW+16:ROW+24] == STYLE
    assert text(blob, ROW) == 'ビッグボルフォッグ'.encode('cp932')
    for row, (reference, style) in BATTLE.items():
        assert struct.unpack_from('>I', blob, row)[0] == reference, hex(row)
        assert blob[row+16:row+24] == bytes.fromhex(style), hex(row)
        assert text(blob, row) == 'ビッグボルフォッグ'.encode('cp932'), hex(row)
    # the range test is exact only while the run holds nothing but these copies
    import aiddata
    lo, hi = RUN
    inside = {o - aiddata.STR_BASE for o, _, _, _ in aiddata.strings(blob)
              if lo <= o - aiddata.STR_BASE <= hi}
    assert inside == {r for r, _ in BATTLE.values()}, sorted(map(hex, inside))


def emit_opt_in(emit, const, assembler):
    emit('lwz', 9, 31, 0)
    const(10, REFERENCE)
    emit('cmplw', 9, 10)
    assembler.br('beq', 'measure')
    lo, hi = RUN
    emit('addi', 10, 9, -lo)
    emit('cmplwi', 10, hi - lo)
    assembler.br('ble', 'measure')
