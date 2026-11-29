"""Guarded 1.02 executable-port preflight. Dry-run only until every guard passes.

Ports the frozen 0.9.7 translation payload, never the original game code. Native
1.02 instructions/data remain the base. No inferred relocation is silently kept.
"""
import argparse
from collections import defaultdict, deque
import hashlib
import gzip
import json
from pathlib import Path
import struct
import sys

from update102_relocations import Relocations, word, signed
from update102_map import ROOT

ENGLISH_SHA = '524de6a457511e68019b9f22599255521de1bc39bd9c79c032871ec26e719e98'
GAP_LO, GAP_HI = 0x789488, 0x790000
CODE_PIECES = ((0x78c200, 0x78d800, 0x78ce88),
               (0x78dc00, 0x78f400, 0x78e488))


def owned(va):
    return GAP_LO <= va < GAP_HI or 0xc00000 <= va < 0xc90000


def oldoff(va):
    return va - (0x3a0000 if va >= 0xc00000 else 0x10000)


def branch_target(w, va):
    op = w >> 26
    if op == 18:
        return signed(w & 0x3fffffc, 26) + (0 if w & 2 else va)
    if op == 16:
        return signed(w & 0xfffc) + (0 if w & 2 else va)
    return None


class Port:
    def __init__(self):
        self.base = (ROOT/'work/EBOOT_dec.elf').read_bytes()
        self.update = (ROOT/'work/ps3_update102_port/EBOOT.elf').read_bytes()
        self.english = (ROOT/'work/output/build_0.9.7_ps3_test4/EBOOT.BIN').read_bytes()
        assert hashlib.sha256(self.english).hexdigest() == ENGLISH_SHA
        # Freeze the reviewed candidate map. Later matching experiments must
        # not silently alter the correspondence used by this guarded port.
        mapbytes=gzip.decompress((ROOT/'platforms/ps3/update102_address_map.json.gz').read_bytes())
        assert hashlib.sha256(mapbytes).hexdigest()=='8e79b9947f8c87eb6aae44406bf3deeb5ca1b3c7ec558f7ed2a381919818ccb7'
        mapping = json.loads(mapbytes)
        self.r = Relocations(self.base, self.update, mapping)
        self.errors, self.writes = [], {}
        self.strings = {}
        self.table_end = 0xc00000
        while word(self.english,oldoff(self.table_end)):
            self.table_end += 8
        assert self.table_end == 0xc0d838
        self.owned_keys = {}
        self.key_cursor = 0xc97000
        # This caller was recompiled with different register allocation. The
        # surrounding draw sequence and its call target were disassembled and
        # compared; bind both call/nop pairs, not a guessed uniform delta.
        assert word(self.base,0xae404-0x10000) == 0x4bfa2cc9
        assert word(self.update,0xade10-0x10000) == 0x4bfa349d
        assert word(self.base,0xae408-0x10000) == word(self.update,0xade14-0x10000) == 0x60000000
        # Centering's copied-record check reads saved LR at frame +0xf0.
        assert self.base[0x410cc:0x410e4]==self.update[0x412ac:0x412c4]
        assert word(self.update,0x415bc)==0xe80100f0

    def map(self, va):
        if va == 0xae408: return 0xade14
        for lo, hi, dst in CODE_PIECES:
            if lo <= va < hi:
                return dst + va - lo
        if GAP_LO <= va < GAP_HI:
            return 0xc90000 + va - GAP_LO
        if 0xc00000 <= va < 0xc90000:
            return va
        if 0xbfcf80 <= va < 0xbfef80:
            return va + 0x480
        try:
            result = self.r.native(va)
        except ValueError as e:
            self.errors.append(str(e)); return None
        if result is None:
            self.errors.append('Unmapped native address %#x' % va)
        return result

    def string(self, va):
        if va in self.strings:
            return self.strings[va]
        o = va - 0x10000
        end = self.base.find(b'\0', o, o + 4096)
        assert 0 <= o < 0x779488 and end >= o
        raw = self.base[o:end + 1]
        # The official update corrects CTR -> CRT in three bonus descriptions.
        # Existing English already names the critical-hit bonus correctly.
        if va in (0x71b7d8,0x71bca0,0x71c1d8):
            assert raw.count('ＣＴＲ'.encode('cp932')) == 1
            raw = raw.replace('ＣＴＲ'.encode('cp932'),'ＣＲＴ'.encode('cp932'))
        cand = self.r.candidate(va)
        if cand is not None and self.update[cand-0x10000:cand-0x10000+len(raw)] == raw:
            result = cand
        else:
            hits, p = [], 0x60baf4
            while True:
                p = self.update.find(raw, p, 0x77ce88)
                if p < 0: break
                if p == 0 or self.update[p-1] == 0:
                    hits.append(p + 0x10000)
                p += 1
            if not hits and o < 0x6090fc:
                # An old content lookup reused a two-byte literal inside code.
                # Own those immutable bytes instead of relying on instruction
                # encoding to continue containing Japanese punctuation.
                result = self.key_cursor
                self.owned_keys[result] = raw
                self.key_cursor += len(raw)
                assert self.key_cursor <= 0xca0000
                self.strings[va] = result
                return result
            if len(hits) != 1:
                self.errors.append('String %#x has %d candidate occurrences' % (va,len(hits)))
                return None
            result = hits[0]
        self.strings[va] = result
        return result

    def put(self, va, value, reason):
        if va is None: return
        assert va % 4 == 0
        if va in self.writes and self.writes[va][0] != value:
            self.errors.append('Conflicting writes %#x: %s / %s' % (va,self.writes[va][1],reason))
        else:
            self.writes[va] = (value,reason)

    def instruction(self, w, va):
        op = w >> 26
        at = self.map(va)
        target = branch_target(w, va)
        if target is not None:
            to = self.map(target)
            if to is None or at is None: return w
            disp = to - (0 if w & 2 else at)
            bits, mask = (26,0x3fffffc) if op == 18 else (16,0xfffc)
            if disp % 4 or not -(1 << (bits-1)) <= disp < 1 << (bits-1):
                self.errors.append('Branch range failure %#x -> %#x' % (va,target)); return w
            return w & ~mask | disp & mask
        if (w >> 16) & 31 == 2 and (op == 14 or 32 <= op <= 55 or op in (58,62)):
            mask = 0xfffc if op in (58,62) else 0xffff
            target = self.map(0x7dd920 + signed(w & mask))
            if target is None: return w
            disp = target - 0x7dd9f8
            if not -32768 <= disp < 32768 or (op in (58,62) and disp % 4):
                self.errors.append('TOC range failure %#x' % va); return w
            return w & ~mask | disp & mask
        return w

    def code(self):
        from update102_ui import UI
        ui=UI();ui.port();assert not ui.errors
        original,revised=ui.search_stub()
        patched=bytearray(self.english)
        patched[0x77e000:0x77e000+len(revised)]=revised
        self.english=bytes(patched)
        changed = [off+0x10000 for off in range(0x200,0x6090fc,4)
                   if word(self.base,off) != word(self.english,off)]
        pending = deque()
        for va in changed:
            target = branch_target(word(self.english,va-0x10000),va)
            if target is not None and owned(target): pending.append(target)
        seen = set()
        while pending:
            va = pending.popleft()
            if va in seen or not owned(va): continue
            w = word(self.english,oldoff(va))
            if not w:
                self.errors.append('Code walk reached padding %#x' % va); continue
            seen.add(va)
            op, target = w >> 26, branch_target(w,va)
            if target is not None:
                if owned(target): pending.append(target)
                if op == 16 or w & 1: pending.append(va+4)
            elif op == 19 and (w >> 1) & 1023 in (16,528):
                if (w >> 21) & 31 != 20 or w & 1: pending.append(va+4)
            else:
                pending.append(va+4)
        self.code_words = seen
        for va in changed + sorted(seen):
            off = oldoff(va)
            if va in changed:
                dst = self.r.candidate(va)
                if dst is None:
                    self.errors.append('Missing native patch site %#x' % va); continue
                a,b = word(self.base,off),word(self.update,dst-0x10000)
                if a != b and self.instruction(a,va) != b:
                    self.errors.append('Native instruction guard %#x: %08x != %08x' % (va,self.instruction(a,va),b))
            self.put(self.map(va),self.instruction(word(self.english,off),va),'instruction')
        # Generated lis/ori pairs are explicit address materializations.
        # Keep both halves bound; do not rewrite isolated integer immediates.
        pairs = set()
        for va in sorted(seen | set(changed) | {a-4 for a in changed}):
            # FSSA record/string offsets, not process addresses. Their resource
            # identity is checked by the separate updated UI resource port.
            if 0x78e008 <= va <= 0x78e17c or 0x78e1b0 <= va <= 0x78e1e0:
                continue
            w = word(self.english,oldoff(va))
            if w >> 26 != 15 or (w >> 16) & 31: continue
            z = word(self.english,oldoff(va+4))
            reg, op2 = (w >> 21) & 31, z >> 26
            if op2 == 24 and (z >> 21) & 31 == reg:
                addr = (w & 0xffff) << 16 | z & 0xffff
                logical = True
            elif op2 == 14 and (z >> 16) & 31 == reg:
                addr = ((w & 0xffff) << 16) + signed(z & 0xffff)
                logical = False
            else: continue
            if not 0x10000 <= addr < 0xc90000: continue
            to = self.map(addr)
            if to is None: continue
            high = to >> 16 if logical else (to + 0x8000) >> 16
            # Replace the unrelocated provisional instruction writes.
            self.writes[self.map(va)] = (w & 0xffff0000 | high,'address high')
            self.writes[self.map(va+4)] = (z & 0xffff0000 | to & 0xffff,'address low')
            pairs.add(va)
        return dict(native_instructions=len(changed), injected_instructions=len(seen), address_pairs=len(pairs),
                    extension_code=[hex(a) for a in seen if a >= 0xc00000])

    def data(self):
        # Complete-referrer replacements are the existing UTF-8 label policy.
        # Match by immutable Japanese bytes so inserted roster entries retain
        # their official 1.02 positions; never copy old table indexes blindly.
        refs = defaultdict(list)
        newrefs = defaultdict(list)
        for off in range(0x780000,0x85a234,4):
            newrefs[word(self.update,off)].append(off)
        for off in range(0x780000,0x859e34,4):
            a = word(self.base,off)
            if 0x6190fc <= a < 0x789488:
                refs[a].append(off)
        handled = set()
        translated = 0
        for ptr, offsets in refs.items():
            values = {word(self.english,o) for o in offsets}
            if len(values) != 1:
                if ptr not in (0x6ec3b8,0x6ec6c8): continue
                # Mehna/Mina and Ray/Rei are intentionally different English
                # names for shared Japanese bytes. Preserve occurrence order
                # only with all eight adjacent table-word guards satisfied.
                newptr = self.string(ptr)
                matches = newrefs[newptr]
                assert len(matches) == len(offsets)
                for old,new in zip(offsets,matches):
                    for delta in (-16,-12,-8,-4,4,8,12,16):
                        a,b = word(self.base,old+delta),word(self.update,new+delta)
                        assert a == b or self.r.candidate(a) == b, (hex(old),delta)
                    self.put(new+0x10000,self.map(word(self.english,old)),'contextual speaker')
                handled.update(offsets); translated += len(matches)
                continue
            to = next(iter(values))
            if not owned(to): continue
            newptr = self.string(ptr)
            if newptr is None: continue
            matches = newrefs[newptr]
            if not matches:
                self.errors.append('Translated pointer %#x has no update references' % ptr); continue
            for off in matches: self.put(off+0x10000,self.map(to),'translated pointer')
            handled.update(offsets); translated += len(matches)
        for off in range(0x6090fc,0x859e34,4):
            if 0x779488 <= off < 0x780000 or off in handled: continue
            if 0x830be0 <= off < 0x831034: continue  # rebuilt SRVC table, separate input
            a,p = word(self.base,off),word(self.english,off)
            if a == p: continue
            dst = self.r.candidate(off+0x10000)
            if dst is None:
                self.errors.append('Unmapped data patch %#x' % (off+0x10000)); continue
            b = word(self.update,dst-0x10000)
            if a != b:
                if not (0x10000 <= a < 0xbfcf80 and self.map(a) == b):
                    self.errors.append('Native data guard %#x -> %#x: %08x != %08x' % (off+0x10000,dst,a,b)); continue
            if owned(p): p = self.map(p)
            self.put(dst,p,'native data')
        # All non-code owned words are data; pointer-like values are relocated
        # only when they lie in mapped native/owned storage. This remains an
        # audit and is not an executable permission heuristic.
        for lo,hi in ((GAP_LO,GAP_HI),(0xc00000,0xc90000)):
            for va in range(lo,hi,4):
                if va in self.code_words: continue
                p = word(self.english,oldoff(va))
                pointer_slot = (0xc00000 <= va < self.table_end or
                                0x78cc00 <= va < 0x78d000 or
                                0x78de00 <= va < 0x78df38 and va % 8 == 0)
                if pointer_slot and p:
                    flags = p & 0xc0000000
                    ptr = p & 0x3fffffff
                    dest = self.string(ptr) if 0x10000 <= ptr < GAP_LO else self.map(ptr)
                    if dest is None: continue
                    p = dest | flags
                self.put(self.map(va),p,'owned data')
        return dict(translated_pointer_refs=translated)

    def materialize(self, srvc_table):
        assert not self.errors
        PH=struct.Struct('>IIQQQQQQ');SH=struct.Struct('>IIQQQQIIQQ')
        old=self.update
        phoff=struct.unpack_from('>Q',old,32)[0]
        phnum=struct.unpack_from('>H',old,56)[0]
        rows=[list(PH.unpack_from(old,phoff+i*PH.size)) for i in range(phnum)]
        assert rows[0][2:7]==[0,0x10000,0x10000,0x77ce88,0x77ce88]
        assert rows[1][2:7]==[0x780000,0x790000,0x790000,0xda234,0x46d400]
        tail=0x85a234;newtail=0xc90000+tail%16;delta=newtail-tail
        out=bytearray(old[:tail])+bytearray(newtail-tail)+bytearray(old[tail:])
        shoff=struct.unpack_from('>Q',old,40)[0]
        shsize,shnum=struct.unpack_from('>HH',old,58)
        assert shsize==SH.size and shoff>=tail
        struct.pack_into('>Q',out,40,shoff+delta)
        rows[0][5]=rows[0][6]=0x780000
        rows[1][5]=rows[1][6]=0x510000
        for i,row in enumerate(rows):
            if row[0]==1 and row[6]==0:row[2]=0xc90000
            PH.pack_into(out,phoff+i*PH.size,*row)
        for i in range(shnum):
            row=list(SH.unpack_from(old,shoff+i*shsize))
            if row[1]!=8 and row[5] and not row[2]&2:
                assert tail<=row[4] and row[4]+row[5]<=len(old)
                row[4]+=delta
            SH.pack_into(out,shoff+delta+i*shsize,*row)
        for va,(value,reason) in self.writes.items():
            assert 0x10000<=va<0xca0000
            struct.pack_into('>I',out,va-0x10000,value)
        for va,raw in self.owned_keys.items():out[va-0x10000:va-0x10000+len(raw)]=raw
        assert len(srvc_table)==277 and srvc_table[0]==0
        struct.pack_into('>277I',out,0x830d10,*srvc_table)
        # Verify original initialized memory outside the explicit patch plan.
        restored=bytearray(out[:tail])
        for va in self.writes:
            o=va-0x10000
            if o<tail:restored[o:o+4]=old[o:o+4]
        restored[40:48]=old[40:48]
        restored[phoff:phoff+PH.size*phnum]=old[phoff:phoff+PH.size*phnum]
        restored[0x830d10:0x831164]=old[0x830d10:0x831164]
        assert restored==old[:tail]
        assert not any(out[tail:0xbfd400-0x10000]),'Native BSS changed'
        active=[r for r in rows if r[0]==1 and r[6]]
        assert len(active)==2 and all(r[1]&3!=3 for r in active)
        assert active[0][3]+active[0][6]==active[1][3]
        assert all(r[2]%r[7]==r[3]%r[7] for r in active)
        assert out[24:32]==old[24:32]
        return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--report',type=Path)
    a = ap.parse_args()
    port = Port()
    code = port.code(); data = port.data()
    report = dict(code=code,data=data,planned_words=len(port.writes),errors=sorted(set(port.errors)),
                  executable_written=False)
    print(json.dumps(report,indent=2),flush=True)
    if a.report:
        assert ROOT/'work' in a.report.resolve().parents and not a.report.exists()
        a.report.write_text(json.dumps(report,indent=2)+'\n')
    return 1 if port.errors else 0


if __name__ == '__main__':
    sys.exit(main())
