"""Port frozen English resources onto 1.02; read-only unless --write is given.

Uses structure identities, preserves official logic, and rejects unknown overlap.
"""
import argparse
from collections import defaultdict
import copy
import difflib
import hashlib
import json
from pathlib import Path
import struct
import sys
import subprocess

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from cpk import CPK
import cpkpatch, rpw, zukan, mtfl, srvc_blocks as S
import manifest, trdata, luarec, patch_lua, digraph
from update102_ui import UI

OLD=ROOT/'work/orig'
EN=ROOT/'work/output/build_0.9.7_ps3_test4'
UPDATE=ROOT/'work/output/rpcs3-update-102-test-20261129/installed-update-102'

def sha(b):return hashlib.sha256(b).hexdigest()
def members(path):
    c=CPK(str(path));return {f['id']:c.read(f) for f in c.files}
def strings(b):
    c=next(x for x in rpw.chunks(b) if x[0]=='j-string')
    return b[c[2]:c[3]].split(b'\0')


class Resources:
    def __init__(self):
        self.reports={};self.plans={};self.srvc_table=None
        self.official={p.name:p for p in UPDATE.rglob('*') if p.is_file()}
        raw=json.loads((EN/'pairs.json').read_text())
        self.mapping={k if len(k)==1 else tuple(k):v for k,v in raw.items()}
        trdata.use_glossary(str(ROOT/'analysis/glossary.json'))
        digraph.use_letters('E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF',cap=22,dilate=.5)
        self.overrides=json.loads((ROOT/'platforms/ps3/update102_dialogue_overrides.json').read_text(encoding='utf-8'))

    def stages(self):
        for st in manifest.STAGES:
            name=st['sdat']
            if name not in self.official:continue
            src=self.official[name];new=members(src)
            oldpath=ROOT/st['cpk']
            old=members(oldpath);en=members(EN/(name+'.cpk'))
            reps={};changed=0
            for k in old:
                if old[k]==en[k]:continue
                if old[k]==new[k]:reps[k]=en[k];continue
                mem=next((m for m in st['members'] if m['id']==k),None)
                assert mem is not None,('Non-dialogue overlap',name,k)
                lines=copy.deepcopy(trdata.records(mem['trans']))
                records=luarec.records(new[k].decode('cp932'))
                rows={(r['event'],r['n']):r for r in records}
                for ov in self.overrides['overrides']:
                    if ov['stage']!=name or ov['member']!=k:continue
                    assert sha(src.read_bytes())==self.overrides['update_stage_sha256'][name]
                    t=next(t for t in lines if isinstance(t,dict) and (t.get('event'),t.get('n'))==(ov['event'],ov['n']))
                    r=rows[ov['event'],ov['n']]
                    assert (t['sha'],t['pid'],sha(t['en'].encode()))==(ov['base_sha'],ov['base_pid'],ov['base_en_sha256'])
                    assert (r['sha'],r['pid'])==(ov['update_sha'],ov['update_pid'])
                    t.update(sha=r['sha'],pid=r['pid'],jp=r['jp'],en=ov.get('en',t['en']))
                reps[k]=patch_lua.patch(new[k],lines,self.mapping);changed+=1
            self.plans[name]=(src,reps)
            self.reports[name]=dict(translated_members=len(reps),overlap_members=changed)

    def aid(self):
        name='AIDDATAPACK.CPK';a=members(OLD/name);b=members(self.official[name]);e=members(EN/name)
        ui=UI();report=ui.port();assert not ui.errors
        reps={0:ui.out}
        for k in a:
            if k==0 or a[k]==e[k]:continue
            assert a[k]==b[k],('AID overlap',k)
            reps[k]=e[k]
        self.plans[name]=(self.official[name],reps);self.reports[name]=report

    def library(self):
        import build_library
        reviews=json.loads((ROOT/'platforms/ps3/update102_library_overrides.json').read_text(encoding='utf-8'))
        reviewed={(r['archive'],r['member'],r['field']):r for r in reviews['reviews']}
        replacements={}
        for name in ('MTZKN_KW.CPK','MTZKN_PT.CPK'):
            pins=reviews['archives'][name]
            for p,key in ((OLD/name,'base_sha256'),(self.official[name],'update_sha256'),(EN/name,'frozen_sha256')):
                assert sha(p.read_bytes())==pins[key]
            a=members(OLD/name);b=members(self.official[name]);e=members(EN/name)
            reps={};corrections=[]
            for k in a:
                if a[k]==b[k]:reps[k]=e[k];continue
                am,af=zukan.parse_ordered(a[k]);bm,bf=zukan.parse_ordered(b[k]);em,ef=zukan.parse_ordered(e[k])
                assert am==bm==em and [t for t,_ in af]==[t for t,_ in bf]==[t for t,_ in ef]
                result=[]
                for (t,x),(_,y),(_,v) in zip(af,bf,ef):
                    if x!=v:
                        if x!=y:
                            assert t in ('DSCR','DSC2')
                            review=reviewed[name,k,t]
                            assert (sha(x),sha(y),sha(v))==(review['base_source_sha256'],review['update_source_sha256'],review['frozen_payload_sha256'])
                            if 'en' in review:
                                v=digraph.encode_mixed(build_library.wrap(review['en']),self.mapping,newline=b'\n')
                                replacements[k,t]=v
                            corrections.append([k,t,sha(x),sha(y)])
                        result.append((t,v))
                    else:result.append((t,y))
                reps[k]=zukan.build(bm,result)
            self.plans[name]=(self.official[name],reps)
            self.reports[name]=dict(entries=len(reps),source_corrections=corrections)
        name='MTV_ALL_KEYWORD_DEF.CPK'
        a=members(OLD/name)[0];b=members(self.official[name])[0];e=members(EN/name)[0]
        ap,bp,ep=map(mtfl.parse,(a,b,e))
        assert ap['ids']==bp['ids']==ep['ids']
        texts={}
        for eid,win in zip(ep['ids'],ep['wins']):
            texts[eid]={t:mtfl.xor(e[0x20+ep['base']+win[fo]:0x20+ep['base']+win[fo]+win[fl]]) for t,fo,fl in mtfl.FIELDS}
        for (eid,tag),value in replacements.items():texts[eid][tag]=value
        result=mtfl.build(b,bp,texts)
        self.plans[name]=(self.official[name],{0:result})
        self.reports[name]=dict(entries=len(texts))

    def core(self):
        name='RPW_DATA.CPK'
        a=members(OLD/name)[0];b=members(self.official[name])[0];e=members(EN/name)[0]
        aj,bj,ej=map(strings,(a,b,e));ass,bss,ess=map(rpw.slots,(a,b,e))
        assert ass.keys()==ess.keys()
        # Recover each released English string from its actual pointer slot.
        values=defaultdict(set)
        for slot,i in ass.items():values[aj[i]].add(ej[ess[slot]])
        # Ordinal strings that are shortened in place retain fullwidth padding.
        for i,x in enumerate(aj):
            if ej[i]!=x:values[x].add(ej[i])
        swap={i:next(iter(values[x])) for i,x in enumerate(bj) if len(values[x])==1 and next(iter(values[x]))!=x and x}
        overrides={};unmapped=[]
        for slot,i in bss.items():
            if slot in ass and aj[ass[slot]]==bj[i]:
                target=ej[ess[slot]]
                if target!=bj[i]:overrides[slot]=target
            elif len(values[bj[i]])>1:unmapped.append(slot)
        assert not unmapped,('Ambiguous updated RPW slots',unmapped[:20])
        out,appended=rpw.build_grown(b,swap,overrides)
        oss=rpw.slots(out);oj=strings(out)
        def unpad(value):
            while value.endswith(rpw.FILL):value=value[:-2]
            return value
        for slot,i in bss.items():
            expected=overrides.get(slot,swap.get(i,bj[i]))
            assert unpad(oj[oss[slot]])==unpad(expected),slot
        self.plans[name]=(self.official[name],{0:out})
        self.reports[name]=dict(swaps=len(swap),context_slots=len(overrides),appended=appended)

    def voice(self):
        a=(OLD/'SRVC.BIN').read_bytes();b=self.official['SRVC.BIN'].read_bytes();e=(EN/'SRVC.BIN').read_bytes()
        at=S.read_table((ROOT/'work/EBOOT_dec.elf').read_bytes())
        bt=struct.unpack_from('>277I',(ROOT/'work/ps3_update102_port/EBOOT.elf').read_bytes(),0x830d10)
        et=S.read_table((EN/'EBOOT.BIN').read_bytes())
        ab,bb,eb=S.parse(a,at),S.parse(b,bt),S.parse(e,et)
        assert S.rebuild(b,bt,{})[0]==b
        reps={};new_strings=[]
        for aa,zz,ee in zip(ab,bb,eb):
            assert aa['n6']==ee['n6']
            values=defaultdict(set)
            for ao,eo in zip(aa['offs'],ee['offs']):
                values[S.string_at(a,aa['pool']+ao)].add(S.string_at(e,ee['pool']+eo))
            def tokens(data,blk):
                cue=blk['offs_at']-blk['n6']*8
                return [(S.string_at(data,blk['pool']+o),data[cue+i*8:cue+i*8+8]) for i,o in enumerate(blk['offs'])]
            oldtokens,newtokens=tokens(a,aa),tokens(b,zz)
            aligned={}
            for match in difflib.SequenceMatcher(None,oldtokens,newtokens,autojunk=False).get_matching_blocks():
                for j in range(match.size):aligned[match.b+j]=match.a+j
            for index,zo in enumerate(zz['offs']):
                off=zz['pool']+zo;raw=S.string_at(b,off);opts=values[raw]
                if len(opts)==1:reps[off]=next(iter(opts))
                elif len(opts)>1:
                    assert index in aligned,('Ambiguous voice',aa['i'],zo)
                    chosen=S.string_at(e,ee['pool']+ee['offs'][aligned[index]])
                    assert off not in reps or reps[off]==chosen
                    reps[off]=chosen
                else:new_strings.append([aa['i'],zo,sha(raw)])
        assert not new_strings,('New voice strings need review',new_strings[:20])
        out,tab,report=S.rebuild(b,bt,reps)
        assert not S.verify(out,tab,b,bt,reps)
        self.plans['SRVC.BIN']=out;self.srvc_table=tab
        self.reports['SRVC.BIN']=dict(blocks=len(report),translated_strings=len(reps),bytes=len(out))

    def prepare(self):
        for f in (self.aid,self.library,self.core,self.voice,self.stages,self.title):
            print('Checking',f.__name__,flush=True);f()
        return self.reports

    def title(self):
        import title_footer
        cp=CPK(str(OLD/'EFFPS3.CPK'))
        source=cp.read(next(f for f in cp.files if f['id']==296))
        font='E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF'
        result=title_footer.apply(source,font,'0.9.9')
        title_footer.verify(source,result,font,'0.9.9')
        self.plans['EFFPS3.CPK']=(EN/'EFFPS3.CPK',{296:result})
        self.reports['EFFPS3.CPK']=dict(title_footer_version='0.9.9')

    def write(self,out,resume=False):
        assert ROOT/'work' in out.resolve().parents
        assert not out.exists() or resume and not (out/'RESOURCE_AUDIT.json').exists()
        out.mkdir(parents=True,exist_ok=resume)
        for name,plan in self.plans.items():
            if isinstance(plan,bytes):(out/name).write_bytes(plan);continue
            src,reps=plan;paths={}
            dest=out/(name+'.cpk' if name.endswith('.SDAT') else name)
            if not dest.exists():
                for k,data in reps.items():
                    p=out/(name+'.member'+str(k));p.write_bytes(data);paths[k]=str(p)
                cpkpatch.build(str(src),str(dest),paths)
            else:assert resume
            checked=CPK(str(dest));original=CPK(str(src))
            cf={f['id']:f for f in checked.files};of={f['id']:f for f in original.files}
            assert cf.keys()==of.keys()
            for k in cf:
                if k in reps:assert checked.read(cf[k])==reps[k],(name,k)
                else:
                    x,y=cf[k],of[k]
                    assert (x['size'],x['extract'])==(y['size'],y['extract'])
                    assert memoryview(checked.buf)[x['offset']:x['offset']+x['size']]==memoryview(original.buf)[y['offset']:y['offset']+y['size']]
            del checked,original
            for p in paths.values():Path(p).unlink()
            if name.endswith('.SDAT') and not (out/name).exists():
                # Use the previously validated v2 SDAT format on disc.
                tool=ROOT/'tools/make_npdata.exe'
                if not tool.exists():tool=ROOT/'work/make_npdata.exe'
                assert tool.exists()
                p=subprocess.run([str(tool),'-e',str(dest),str(out/name),'2','0','00','1','16','0','','0'],capture_output=True)
                assert p.returncode==0 and (out/name).exists(),p.stderr
            print('Wrote',name,flush=True)
        (out/'srvc-table.json').write_text(json.dumps(self.srvc_table))
        (out/'RESOURCE_AUDIT.json').write_text(json.dumps(self.reports,indent=2)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--write',type=Path);ap.add_argument('--resume',action='store_true');args=ap.parse_args()
    r=Resources();report=r.prepare()
    print(json.dumps(report,indent=2),flush=True)
    if args.write:r.write(args.write,resume=args.resume)
    else:print('DRY RUN: no writes')
