"""Keep expanded English nicknames out of Vita's native 31-byte caption.

Vita independently has a 31-byte clear at 0x8107abde and name copies at
0x8107ae48/aff2/b0c0 into +0xf94, adjacent to dialogue at +0xfb3. Unlike
the PS3 executable transport, fixed short IDs here travel through RPW and
the caption unchanged; the existing native draw lookup expands them only
after the copy. Full/status names and other uses of shared strings stay full.
"""
from category_port import require
import rpw

CAPACITY=31
PREFIX=b'^BN'


def bindings(raw,swap,overrides):
    js=rpw.jstrings(raw);out=[]
    for slot,index in sorted(rpw.slots(raw).items()):
        if slot[0]!='pilot-nw' or slot[2]!=0:continue
        payload=overrides.get(slot,swap.get(index,js[index].encode('cp932')))
        require(isinstance(payload,bytes) and b'\0' not in payload,'Bad nickname payload')
        if len(payload)<CAPACITY:continue
        # Per-record identity, not a singular/plural or global JP-name merge.
        alias=PREFIX+('%05X'%slot[1]).encode('ascii')
        require(len(alias)==8 and alias not in raw,'Battle nickname alias collision')
        require(len(payload)<=256,'Battle nickname exceeds draw lookup line budget')
        out.append(dict(slot=slot,source=js[index],alias=alias,payload=payload))
    require(len({r['alias'] for r in out})==len(out),'Duplicate battle nickname IDs')
    return out


def hooks(port,executable,info,regions):
    import ui_text,vwf
    from inspect_vwf import segment
    text,base=segment(executable,info)
    guards={0x8107abde:'addw r0,r4,#0xf94; movs r1,#0; movs r2,#0x1f; blx #0x8121db90',
            0x8107abea:'addw r0,r4,#0xfb3',
            0x8107ae44:'addw r0,r9,#0xf94; blx #0x8121dc20',
            0x8107afee:'addw r0,r11,#0xf94; blx #0x8121dc20',
            0x8107b0bc:'addw r0,r11,#0xf94; blx #0x8121dc20'}
    for address,assembly in guards.items():
        expected=vwf.assemble(assembly,address)
        require(text[address-base:address-base+len(expected)]==expected,
                'Native battle caption capacity/copy changed')
    raw,swap,over,_=port.gameplay_plan();plan=bindings(raw,swap,over);result={}
    for row in plan:
        alias=row['alias']
        for key in {alias,ui_text.converted_key(alias.decode('ascii'),executable,info)}:
            require(not any(key+b'\0' in r for r in regions),'Battle alias executable collision')
            require(key not in result or result[key]==row['payload'],'Battle alias conflict')
            result[key]=row['payload']
    return result,dict(deferred_records=len(plan),native_capacity=CAPACITY,
                       alias_bytes=8,expansion='existing draw-time lookup only',
                       status_names_unchanged=True,runtime_tested=False)
