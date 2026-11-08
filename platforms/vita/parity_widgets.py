"""Native split training/team labels, scoped DEF and complete-line aliases.

Bindings below were inventoried from the pinned Vita ASSF, not PS3 addresses.
Numeric records and blank/unknown states are not selected. All replacements
fit original unique string slots, preserving pointers, sections and controls.
"""
from category_port import require,digest,encoded
from prepare_vwf import line_widths

ROWS={
    0xB6214:('所持ＰＰ\n必要ＰＰ\n残りＰＰ','ui_hook:r_6b15af9a0057cdc8',128),
    0xB6334:('所持\n必要\n残り','ui_hook:r_6b15af9a0057cdc8',128),
    0xB5A74:('防御','ui_hook:r_1568ff6298b12b96',76),
}
BLANKS={off:'ＰＰ\nＰＰ\nＰＰ' for off in (0xB5814,0xB58B4,0xB6354)}
for off in (0xB57F4,0xB5894):
    ROWS[off]=('所持\n必要\n残り','ui_hook:r_6b15af9a0057cdc8',128)
# Compact list and full shop headings are intentionally different catalog
# entries. Bind their widgets, not the ambiguous Japanese word globally.
for off,mid in ((0xA2694,'r_7f2318a37843ae64'),
                (0xA26F4,'r_4b764c845ba4bb77'),
                (0xA2AF4,'r_22a9c653a7f2b8b7')):
    ROWS[off]=('強化システム','ui.trader_ui:'+mid,240)
for off in (0xA27D4,0xA2B54):BLANKS[off]='個'
# Independently inventoried native Team Setup title variants; NEXT remains
# between the two suffix records and is deliberately not selected.
for start in (0xA0474,0xA0774,0xA0934):
    ROWS[start]=('チー','ui.intermission_layout:r_58b3876c3bfc2e57',240)
    BLANKS[start+32]='編成'
    BLANKS[start+96]='ム'
ROWS[0xA05B4]=('タッグ','ui.intermission_layout:r_58b3876c3bfc2e57',240)
BLANKS[0xA05D4]='編成'
for start in (0xA0434,0xA04F4,0xA0534,0xA0574,0xA0734,0xA08F4):
    ROWS[start]=('タッグ編成','ui.intermission_layout:r_58b3876c3bfc2e57',240)
for start in (0xA8314,0xA8394,0xA8414,0xA8494,0xB5BF4,0xB5C74,0xB5ED4):
    ROWS[start]=('パラメータ','ui_hook:r_da1174533722333f',260)
    BLANKS[start+32]='上昇'
for start in (0xA8354,0xA83D4,0xA8454,0xA84D4,0xB5C34,0xB5CB4,0xB5F14):
    ROWS[start]=('スキル','ui_hook:r_fdeb8162976e72c1',260)
    BLANKS[start+32]='修得'


def bindings(raw,port):
    import ui_layout
    from roster_library_fixes import unique
    require(digest(raw)==ui_layout.SOURCE_SHA,'Native parity widget source changed')
    native=ui_layout.records(raw);rows=[];index=0
    for off,(jp,mid,budget) in sorted(ROWS.items()):
        ptr,source=native[off]
        require(source==jp,'Native parity widget identity changed')
        unique(native,ptr,jp)
        en=port.text(port.catalog.text(mid));lines=en.split('\n')
        require(len(lines)==len(jp.split('\n')),'Parity widget line count changed')
        aliases=['!%03X'%(index+i) for i in range(len(lines))];index+=len(lines)
        alias='\n'.join(aliases)
        require(len(alias)<=len(jp.encode('cp932')),'Parity alias exceeds native slot')
        require(all(a.encode() not in raw for a in aliases),'Parity alias collision')
        width=max(line_widths(en,port.widths))*raw[off+19]/32
        require(width<=budget,'Parity label exceeds native panel: '+mid)
        rows.append(dict(record=off,pointer=ptr,source=jp,message=mid,alias=alias,
                         text=en,width=width,budget=budget))
    return rows


def apply(raw,out,port,allowed):
    import ui_layout
    from roster_library_fixes import unique
    rows=bindings(raw,port);native=ui_layout.records(raw)
    for r in rows:
        ptr=r['pointer'];payload=r['alias'].encode()+b'\0'
        require(out[ptr:ptr+len(payload)]==raw[ptr:ptr+len(payload)],'Overlapping parity widget edit')
        out[ptr:ptr+len(payload)]=payload;allowed.update(range(ptr,ptr+len(payload)))
    for off,jp in BLANKS.items():
        ptr,source=native[off];require(source==jp,'Parity suffix changed')
        unique(native,ptr,jp)
        require(out[ptr]==raw[ptr],'Overlapping suffix edit')
        out[ptr]=0;allowed.add(ptr)
    return dict(rows=rows,hidden_suffixes=[hex(x) for x in BLANKS],runtime_tested=False)


def hooks(port,executable,info,regions):
    import ui_layout,ui_text
    archive=port.cpk(ui_layout.ARCHIVE);raw=archive.read(next(e for e in archive.files if e['id']==0))
    result={}
    for row in bindings(raw,port):
        pairs=[(row['alias'],row['text'])]
        if '\n' in row['alias']:pairs+=list(zip(row['alias'].split('\n'),row['text'].split('\n')))
        for alias,en in pairs:
            for key in {alias.encode(),ui_text.converted_key(alias,executable,info)}:
                require(not any(b'\0'+key+b'\0' in r for r in regions),'Native alias collision')
                require(key not in result,'Duplicate parity alias')
                result[key]=encoded(en,port.mapping)
    return result
