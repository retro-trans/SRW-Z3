"""November 19 Vita warning and Sub Order geometry, pinned native ASSF only."""
import struct
from category_port import require, digest, encoded

WARNING = (0xAA354, 0xAA374)
GAPS = {0xA7334: 'so_can_pick', 0xA77B4: 'so_got_pp',
        0xA7814: 'so_got_kills', 0xA7874: 'so_got_exp',
        0xA78D4: 'so_got_funds'}
ALIASES = ('!WR0', '!WR1')


def warning(port):
    prefix = port.catalog.text('ui.weapon_requirements:r_0f01f91c31f8ec5e')
    tail = port.catalog.text('ui.weapon_requirements:r_068d7f4170519e1f')
    # The highlighted word is the first word of the existing shared tail.
    accent = tail.split(' ', 1)[0]
    require(accent == 'requirements', 'Weapon warning needs locale review')
    return prefix + tail, prefix, accent


def apply(raw, out, port, allowed):
    import ui_layout
    from roster_library_fixes import unique
    require(digest(raw) == ui_layout.SOURCE_SHA, 'Combat report source changed')
    native = ui_layout.records(raw); audit = []
    def place(off, pixel):
        struct.pack_into('<f', out, off+4, (pixel-640)/640)
        out[off+23] &= ~0x40
        allowed.update(range(off+4, off+8)); allowed.add(off+23)
    full, prefix, accent = warning(port)
    width = lambda s: sum(port.widths.get(c,32) for c in s)*28/32
    require(width(full) <= 1000, 'Warning exceeds native panel')
    center = 640 + struct.unpack_from('<f', raw, WARNING[0]+4)[0]*640
    left = center-width(full)/2
    for off, jp, alias, text, x in zip(WARNING,
            ('下記の使用条件を満たしていません。', '使用条件'),
            ALIASES, (full, accent), (left, left+width(prefix))):
        p, actual = native[off]
        require(actual == jp and raw[off+19] == 28 and raw[off+23] == 0x40,
                'Warning widget identity changed')
        unique(native,p,jp)
        require(alias.encode() not in raw and len(alias) <= len(jp.encode('cp932')),
                'Warning alias collision or overflow')
        payload = alias.encode()+b'\0'
        out[p:p+len(payload)] = payload; allowed.update(range(p,p+len(payload)))
        place(off,x)
        audit.append(dict(record=hex(off), text=text, left=x))
    for off, key in GAPS.items():
        mid = 'ui_aiddata:team_order_'+key
        jp = port.catalog.definition(mid)['source']; en = port.catalog.text(mid)
        size = 25 if key == 'so_can_pick' else 28
        require(native[off][1] == jp and raw[off+19] == size and raw[off+23]&0x40,
                'Sub Order gap source/style changed')
        require(en.count('　') == jp.count('　') and '　'*jp.count('　') in jp,
                'Live-number gap changed')
        # Preserve the original fixed-cell number slot. Latin measurement
        # changes the prefix width, so move just the sentence to compensate.
        center = 640 + struct.unpack_from('<f',raw,off+4)[0]*640
        slot = center-len(jp)*size/2 + len(jp.split('　')[0])*size
        advance = lambda text: sum(port.widths.get(c,32) for c in text)*size/32
        left = slot-advance(en.split('　')[0])
        require(32 <= left and left+advance(en) <= 1248, 'Sub Order exceeds screen')
        place(off,left)
        audit.append(dict(record=hex(off), message=mid, gap_start=slot,
                          gap_width=jp.count('　')*size, left=left))
    return audit


def hooks(port, executable, info, regions):
    import ui_text
    full, prefix, accent = warning(port); rows = {}
    for alias, text in zip(ALIASES, (full,accent)):
        for key in (alias.encode(), ui_text.converted_key(alias,executable,info)):
            require(not any(key in r for r in regions), 'Warning alias matches executable')
            rows[key] = encoded(text,port.mapping)
    return rows
