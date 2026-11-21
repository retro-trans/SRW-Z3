"""Byte-addressed suffix pooling must preserve every emitted string."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import eboot
import check_stage


class HookSuffixTests(unittest.TestCase):
    def test_odd_newline_suffixes_share_exact_bytes(self):
        self.assertTrue(check_stage.widths_ready())
        root=Path('work/build_0.9.3_ps3_20261020')
        blob=bytearray((root/'EBOOT.BIN').read_bytes())
        mapping=json.loads((root/'pairs.json').read_text())
        segs=eboot._segments(blob)
        header=bytes(blob[:512])
        struct.pack_into('>I',blob,eboot._off(segs,eboot.NAME_SITE),eboot.NAME_ORIG)
        source={'甲乙\n丙丁':'Alpha\nBeta','丙丁':'Beta'}
        with patch.object(eboot,'load_ui_hook',return_value=source):
            count,skip,*_=eboot.name_hook(blob,segs,{},mapping)
        self.assertEqual((count,skip),(2,0));self.assertEqual(header,bytes(blob[:512]))
        entries={}
        for i in range(count):
            key,value=struct.unpack_from('>II',blob,eboot._off(segs,eboot.NAME_TBL)+8*i)
            entries[bytes(eboot._cstr(blob,eboot._off(segs,key)))]=(key,value&0x3fffffff)
        long,short=(entries[s.encode('cp932')] for s in ('甲乙\n丙丁','丙丁'))
        self.assertEqual(short[0],long[0]+5)
        self.assertEqual(short[1],long[1]+len(eboot._encode_marked('Alpha\n',mapping)))
        self.assertEqual(short[0]%2,1);self.assertEqual(short[1]%2,1)
        for jp,en in source.items():
            ptr=entries[jp.encode('cp932')][1]
            self.assertEqual(bytes(eboot._cstr(blob,eboot._off(segs,ptr))),eboot._encode_marked(en,mapping))

    def test_native_reader_uses_byte_loads(self):
        raw=Path('work/EBOOT_dec.elf').read_bytes()
        # Native first-byte/second-byte fetches, not lhz from the text pointer.
        self.assertEqual(struct.unpack_from('>I',raw,0x41ec)[0],0x89290000)
        self.assertEqual(struct.unpack_from('>I',raw,0x4488)[0],0x880b0000)

    def test_resident_suffix_sharing_respects_owned_copy_exclusions(self):
        root=Path('work/output/build_0.9.6_ps3')
        original=bytearray((root/'EBOOT.BIN').read_bytes())
        mapping=json.loads((root/'pairs.json').read_text())
        segs=eboot._segments(original)
        parent='甲乙丙丁甲乙丙丁'
        child='丁甲乙丙丁'
        # A controlled immutable native fixture; production still finds and
        # checks real resident keys. Put a NUL on both sides for native search.
        va=0x78e000;at=eboot._off(segs,va)
        raw=parent.encode('cp932')+b'\0'
        original[at-1:at+len(raw)]=b'\0'+raw
        for forced in (False,True):
            b=bytearray(original)
            struct.pack_into('>I',b,eboot._off(segs,eboot.NAME_SITE),eboot.NAME_ORIG)
            own={child} if forced else set()
            with patch.object(eboot,'load_ui_hook',return_value={child:'Short'}), \
                 patch.object(eboot,'UI_OWN_COPY',own), \
                 patch.object(eboot,'UI_KEY_VWF',set()):
                count,skip,*_=eboot.name_hook(b,segs,{parent:'Long'},mapping)
            self.assertEqual((count,skip),(2,0))
            rows={}
            for i in range(count):
                key,_=struct.unpack_from('>II',b,eboot._off(segs,eboot.NAME_TBL)+8*i)
                rows[bytes(eboot._cstr(b,eboot._off(segs,key)))]=key
            pointer=rows[child.encode('cp932')]
            if forced:self.assertGreaterEqual(pointer,eboot.EXT_VA)
            else:self.assertEqual(pointer,va+len(parent.encode('cp932'))-len(child.encode('cp932')))
            self.assertEqual(b[at:at+len(raw)],raw)
            self.assertEqual(b[:512],original[:512])


if __name__=='__main__':unittest.main()
