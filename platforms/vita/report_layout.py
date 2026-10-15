"""Native Vita menu fixes from the October 10 six-screenshot report.

Only verified ASSF records are selected. Shared PS3 wording is reused, while
coordinates, mode flags and style indexes are native Vita layout decisions.
"""
import struct
from category_port import require,encoded

SPLIT=(0xA8DF4,0xA8E14,0xA8E34,0xA8E54)
WEAPON=(0xA0674,0xBA094)
THEMES={0xA61D4:'専用曲',0xA6234:'機体設定曲'}
CUSTOM=(0xAAA34,0xAAA54)
HINTS={0xA5434:('：表情','ui_hook:r_19631c3492e99773'),
       0xA5454:('：台詞','ui_hook:r_a49cb27d62c078ed')}
CHANGED_RECORDS=set(SPLIT+WEAPON+CUSTOM)|set(THEMES)


def apply(raw,out,port,allowed):
    import ui_layout,command_layout
    native=ui_layout.records(raw);report=[]
    labels=command_layout.LABELS[13:17]
    sources=('味方部隊／','敵','味方','／敵部隊')
    def x(off,value):
        struct.pack_into('<f',out,off+4,value);allowed.update(range(off+4,off+8))
    for i,(off,jp,en) in enumerate(zip(SPLIT,sources,labels)):
        require(native[off][1]==jp and raw[off+23]==0x7c,'Command split source changed')
        # Exact shared labels have no extra leading/trailing spaces. Put a
        # real ten-pixel gap between the two separately colored components.
        pair=labels[:2] if i<2 else labels[2:]
        widths=[sum(port.widths[c] for c in s)*28/32 for s in pair]
        offset=-(widths[1]+10)/2 if i%2==0 else (widths[0]+10)/2
        x(off,(0.5+offset)/640)
        out[off+8:off+12]=raw[SPLIT[0]+8:SPLIT[0]+12]
        allowed.update(range(off+8,off+12))
        out[off+16:off+22]=bytes((28,28,26,28,28,28))
        allowed.update(range(off+16,off+22))
        # The live quad size comes from style index, not requested size.
        # Retain the blue/red color nibble while matching the 28px style.
        out[off+22]=(raw[off+22]&0xf0)|1;allowed.add(off+22)
        report.append(dict(record=off,source=jp,text=en,split_pair=True))
    for off in WEAPON:
        require(native[off][1]=='武器性能' and raw[off+23]==0,'Weapon title source changed')
        x(off,(400-640)/640)
        out[off+23]=0x40;allowed.add(off+23)
        report.append(dict(record=off,source='武器性能',center=400))
    for off,jp in THEMES.items():
        require(native[off][1]==jp and raw[off+23]==0x40 and raw[off+22]==1,
                'Settings theme selection source changed')
        # Parent option positions target the old Japanese caption center.
        # Anchor English at that caption's original left edge, inside the
        # existing brackets. This also aligns the active/inactive layers.
        x(off,struct.unpack_from('<f',raw,off+4)[0]-len(jp)*28/1280)
        out[off+23]&=~0x40;allowed.add(off+23)
        report.append(dict(record=off,source=jp,theme_left_anchor=True))
    # PS3 already aligns this colored substring with its sentence. Native
    # Vita records have different positions; derive their own original left
    # edge and preserve native colors, icon, font, baseline and panel geometry.
    base,accent=CUSTOM
    names=[port.catalog.definition('ui_aiddata:team_order_'+key)['source']
           for key in ('cb_got','cb_got_accent')]
    english=[port.text(port.catalog.text('ui_aiddata:team_order_'+key))
             for key in ('cb_got','cb_got_accent')]
    require(english[0].startswith(english[1]),'Custom Bonus accent is no longer a prefix')
    left=struct.unpack_from('<f',raw,base+4)[0]-len(names[0])*28/1280
    for off,jp in zip(CUSTOM,names):
        require(native[off][1]==jp and raw[off+23]==0x40 and raw[off+22]&15==1
                and raw[off+16:off+22]==bytes.fromhex('1c1c1a1c1c30'),
                'Custom Bonus notification source changed')
        x(off,left);out[off+23]&=~0x40;allowed.add(off+23)
        report.append(dict(record=off,source=jp,custom_bonus_accent=True))
    require(640+left*640+sum(port.widths[c] for c in english[0])*28/32<1180,
            'Custom Bonus sentence exceeds native panel')
    # Shared Face/Lines wording fits the original right-hand hint column.
    # Do not shift button sprites or alter their input mappings.
    for off,(jp,mid) in HINTS.items():
        require(native[off][1]==jp and raw[off+16:off+24]==bytes.fromhex('201f121515152600'),
                'Character Library hint source changed')
        en=port.text(port.catalog.text(mid))
        right=640+struct.unpack_from('<f',raw,off+4)[0]*640
        right+=sum(port.widths.get(c,32) for c in en)*21/32
        require(right<=1264,'Character Library hint exceeds right safe edge: '+mid)
    return report


def hooks(port,raw,existing):
    import ui_layout,command_layout,intermission_layout
    native=ui_layout.records(raw);result={}
    for off,en in zip(SPLIT,command_layout.LABELS[13:17]):
        result[native[off][1].encode('cp932')]=encoded(en,port.mapping)
    # Reuse PS3's compact Voice row: its reserved parentheses hold a native
    # triangle icon and independently drawn Play caption. Don't move icons.
    source='・音声設定（　：　　）'
    compact=encoded(port.text(intermission_layout.PARTS[source]),port.mapping)
    require(any(jp.startswith(source) for _,jp in native.values()),'Settings row missing')
    result[source.encode('cp932')]=compact
    for _,jp in native.values():
        key=jp.encode('cp932')
        if jp.startswith(source+'\n') and key in existing:
            value=existing[key]
            require(value.count(b'\n')==jp.count('\n'),'Settings translated line count changed')
            result[key]=compact+b'\n'+value.split(b'\n',1)[1]
    return result
