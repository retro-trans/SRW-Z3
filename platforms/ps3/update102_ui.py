"""Read-only semantic audit of the official 1.02 FSSA menu resource port."""
from collections import Counter
import difflib
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from cpk import CPK


def u32(b,o): return struct.unpack_from('>I',b,o)[0]


def cstr(b,o):
    assert 0 <= o < len(b)
    end=b.index(b'\0',o)
    return b[o:end]


class UI:
    def __init__(self):
        up=ROOT/'work/output/rpcs3-update-102-test-20261129/installed-update-102'
        paths=(ROOT/'work/orig/AIDDATAPACK.CPK',next(up.rglob('AIDDATAPACK.CPK')),
               ROOT/'work/output/build_0.9.7_ps3_test4/AIDDATAPACK.CPK')
        blobs=[]
        for path in paths:
            cp=CPK(str(path));blobs.append(cp.read(next(f for f in cp.files if f['id']==0)))
        self.old,self.new,self.en=blobs
        self.oldbase,self.newbase=(u32(b,0x20) for b in blobs[:2])
        self.oldrecords,self.newrecords=(u32(b,0x48) for b in blobs[:2])
        self.errors=[]
        self.record_map={}
        def keys(b):
            base,start,end=u32(b,0x20),u32(b,0x48),u32(b,0x4c)
            assert (end-start)%32==0
            return [(cstr(b,base+u32(b,o)),b[o+4:o+32]) for o in range(start,end,32)]
        oldkeys,newkeys=keys(self.old),keys(self.new)
        for block in difflib.SequenceMatcher(None,oldkeys,newkeys,autojunk=False).get_matching_blocks():
            for i in range(block.size):
                self.record_map[self.oldrecords+(block.a+i)*32]=self.newrecords+(block.b+i)*32
        self.counts=dict(old_records=len(oldkeys),new_records=len(newkeys),mapped=len(self.record_map))

    def port(self):
        old,new,en=self.old,self.new,self.en
        out=bytearray(new);covered=set();translated=0;geometry=0
        stringmap={};text_refs={}
        def intern(raw):
            if raw not in stringmap:
                out.extend(bytes(-len(out)%4))
                stringmap[raw]=len(out)
                out.extend(raw+b'\0')
            return stringmap[raw]
        for o in range(self.oldrecords,u32(old,0x4c),32):
            source=cstr(old,self.oldbase+u32(old,o))
            target=cstr(en,self.oldbase+u32(en,o))
            src_off=self.oldbase+u32(old,o)
            # The builder can use original inter-string padding for a short
            # translation. Cover only the original source and NUL padding.
            end=src_off+len(source)
            while end<len(old) and old[end]==0:end+=1
            covered.update(range(src_off,end))
            covered.update(range(o,o+32))
            n=self.record_map.get(o)
            if n is not None:
                text_refs[u32(old,o)]=u32(new,n)
            if source==target and old[o+4:o+32]==en[o+4:o+32]:continue
            if n is None:
                self.errors.append('Unmapped changed widget %#x'%o);continue
            assert cstr(new,self.newbase+u32(new,n))==source
            if source!=target:
                struct.pack_into('>I',out,n,intern(target)-self.newbase);translated+=1
            for delta in range(4,32):
                if old[o+delta]!=en[o+delta]:
                    assert new[n+delta]==old[o+delta]
                    out[n+delta]=en[o+delta];geometry+=1
        uncovered=[i for i,(a,b) in enumerate(zip(old,en)) if a!=b and i not in covered]
        # Support-popup mesh vertices belong to a section moved by the update.
        # Compare each entire original vertex, then copy only its translated X.
        from support_popup_layout import GROUPS
        section_delta=u32(new,0x18)-u32(old,0x18)
        assert section_delta==0x70
        vertices=0
        for group in GROUPS:
            for entry in group:
                start=entry[0]
                for o in range(start,start+80,16):
                    n=o+section_delta
                    assert old[o:o+16]==new[n:n+16]
                    assert old[o+4:o+16]==en[o+4:o+16]
                    out[n:n+4]=en[o:o+4]
                    covered.update(range(o,o+16));vertices+=1
        uncovered=[i for i in uncovered if i not in covered]
        if uncovered:self.errors.append('Unported original UI edits')
        self.counts.update(translated_widgets=translated,geometry_bytes=geometry,
                           uncovered_changed_bytes=len(uncovered),
                           uncovered_regions=dict(Counter(hex(i//0x1000*0x1000) for i in uncovered)),
                           samples=[hex(i) for i in uncovered[:25]])
        self.out=bytes(out);self.text_refs=text_refs;self.uncovered=uncovered
        return self.counts

    def search_stub(self):
        import search_layout as s, battle_unit_name_layout as b, pilot_name_layout as p
        original=s.stub()
        frozen=(ROOT/'work/output/build_0.9.7_ps3_test4/EBOOT.BIN').read_bytes()
        assert frozen[s.CAVE-0x10000:s.CAVE-0x10000+len(original)]==original
        s.RECORD_BASE=self.newrecords
        s.GRID=tuple(self.record_map[x] for x in s.GRID)
        s.TABS=tuple(self.record_map[x] for x in s.TABS)
        s.GRID_STRINGS=tuple(self.text_refs[x] for x in s.GRID_STRINGS)
        b.TEMPLATES={self.record_map[k]:(self.text_refs[v],style) for k,(v,style) in b.TEMPLATES.items()}
        for mod in (b,p):
            lo,hi=mod.RUN
            refs=sorted(k for k in self.text_refs if lo<=k<=hi)
            assert all(self.text_refs[k]-k==self.text_refs[lo]-lo for k in refs)
            mod.RUN=(self.text_refs[lo],self.text_refs[hi])
        p.REFERENCE=self.text_refs[p.REFERENCE]
        result=s.stub()
        assert len(result)==len(original)
        return original,result


if __name__=='__main__':
    import json
    ui=UI();print(json.dumps(ui.port(),indent=2));print(ui.errors)
    print('READ ONLY: no resource written')
