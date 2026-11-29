"""Build local English 0.9.9 merged 1.02 disc. Dry-run first; never publishes."""
import argparse
import json
from pathlib import Path
import subprocess

import build_update102_control as ctl
import preserved_iso
from update102_english import Port
from update102_resources import EN,UPDATE,sha

b,c,d=ctl.b,ctl.c,ctl.d
ROOT=c.ROOT

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--resources',type=Path,default=ROOT/'work/ps3_update102_port/resources')
    ap.add_argument('--out',type=Path,default=ROOT/'work/output/ps3-0.9.9-update102-test1')
    ap.add_argument('--write',action='store_true');args=ap.parse_args()
    out=args.out.resolve();res=args.resources.resolve()
    assert ROOT/'work/output' in out.parents and not out.exists()
    assert c.digest(b.ORIGINAL)==b.ORIGINAL_SHA
    assert c.digest(b.FSELF)==d.FSELF_SHA256
    inventory,primary=c.read_inventory(b.ORIGINAL)
    from collections import defaultdict
    by_name=defaultdict(list)
    for n in inventory:by_name[Path(n).name].append(n)
    names={name:paths[0] for name,paths in by_name.items() if len(paths)==1}
    frozen=json.loads((EN/'build_manifest.json').read_text())
    replacements={}
    for name,expected in frozen['files'].items():
        p=EN/name
        assert p.stat().st_size==expected['bytes'] and c.digest(p)==expected['sha256'],name
        if name in ('pairs.json','pairs_lib.json','widths.json','message_coverage.json'):continue
        assert name in names,name
        replacements[names[name]]=p
    receipt=json.loads((UPDATE.parent/'update-files.json').read_text())['files']
    for name,expected in receipt.items():
        p=UPDATE/name
        assert p.stat().st_size==expected['size'] and c.digest(p)==expected['sha256']
        if name.startswith('USRDIR/'):replacements['/PS3_GAME/'+name]=p
    report=json.loads((res/'RESOURCE_AUDIT.json').read_text())
    for name in report:
        assert name in names and (res/name).exists(),name
        replacements[names[name]]=res/name
    port=Port();code=port.code();data=port.data();assert not port.errors,port.errors
    tab=json.loads((res/'srvc-table.json').read_text())
    assert tab[-1]==(res/'SRVC.BIN').stat().st_size
    elf=port.materialize(tab)
    sfo=ctl.disc_sfo(b.read_member(b.ORIGINAL,inventory['/PS3_GAME/PARAM.SFO']))
    print('Verified English 1.02 plan:',len(replacements),'files; ELF bytes',len(elf),flush=True)
    print('Two active LOADs, preserved native BSS/entry/TLS; fresh-install test required.',flush=True)
    if not args.write:print('DRY RUN: no writes');return
    out.mkdir()
    elfpath=out/'EBOOT-1.02-English.elf';elfpath.write_bytes(elf)
    original=b.read_member(b.ORIGINAL,inventory[d.EBOOT])
    wrapped,wrapper=d.wrap(elfpath,original,b.FSELF,out/'wrapper-generated.bin')
    assert b.rpc_decode(wrapped)==elf
    (out/'EBOOT.BIN').write_bytes(wrapped);(out/'PARAM.SFO').write_bytes(sfo)
    replacements[d.EBOOT]=out/'EBOOT.BIN';replacements['/PS3_GAME/PARAM.SFO']=out/'PARAM.SFO'
    expected={}
    with b.ORIGINAL.open('rb') as stream:
        for name,entry in inventory.items():
            expected[name]=d.info(replacements[name]) if name in replacements else dict(bytes=entry['size'],sha256=c.bounded_hash(stream,entry['lba']*2048,entry['size']))
    image=preserved_iso.write(out/'SRW-Z3-English-0.9.9-update1.02-test1.iso',b.ORIGINAL,inventory,primary,replacements,expected)
    audit=dict(schema=1,version='0.9.9',application_version='01.02',variant='test1',source_sha256=b.ORIGINAL_SHA,
               image=image,elf_sha256=sha(elf),wrapper=wrapper,code=code,data=data,files=expected,
               rpcs3_tested=False,hardware_tested=False,released=False,install_assumption='clean-no-installed-update')
    (out/'BUILD_AUDIT.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('VERIFIED LOCAL IMAGE',image,flush=True)

if __name__=='__main__':main()
