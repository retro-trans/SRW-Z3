"""Source-only regression for the screenshot's missing unit name."""
import json
import struct
from pathlib import Path
import unittest
from unittest.mock import patch

from cpk import CPK
import digraph as dg
import localization
import rpw
import terms


class AxioNightbirdTests(unittest.TestCase):
    def test_runtime_name_hook_resolves_external_unit_name(self):
        import eboot
        jp=localization.english().definition('glossary:axio_nightbird')['source']
        en=localization.english().text('glossary:axio_nightbird')
        b=bytearray(Path('work/EBOOT_dec.elf').read_bytes())
        eboot.add_segment(b)
        mapping=json.loads(Path('work/build_0.9.4_ps3_dlc_20261106_r3/pairs.json').read_text())
        segs=eboot._segments(b)
        with patch.object(eboot,'load_ui_hook',return_value={}), patch.object(eboot,'HOOK_ALL_SET',{jp}):
            count,skipped,*_=eboot.name_hook(b,segs,{jp:en},mapping)
        self.assertEqual((count,skipped),(1,0))
        key,value=struct.unpack_from('>II',b,eboot._off(segs,eboot.NAME_TBL))
        self.assertEqual(eboot._cstr(b,eboot._off(segs,key)),jp.encode('cp932'))
        self.assertEqual(eboot._cstr(b,eboot._off(segs,value)),dg.encode_mixed(en,mapping))

    def test_canonical_term_and_native_display_slots(self):
        cat = localization.english()
        glossary = cat.legacy('analysis/glossary.json')
        names = {t['jp']:t['en'] for t in glossary['terms'] if t.get('en')}
        jp = 'アクシオ・ナイトバード'
        self.assertEqual(names[jp], 'Axio Nightbird')
        self.assertEqual(terms.expand('$$'+jp+'$$',terms.index(glossary)), 'Axio Nightbird')
        k = CPK('work/lib/RPW_DATA.CPK'); original = k.read(k.files[0])
        strings = rpw.jstrings(original); index = strings.index(jp)
        native_slots = rpw.slots(original)
        self.assertEqual([slot for slot,i in native_slots.items() if i==index],
                         [('robot',877,2),('robot',877,3)])
        debug_index = strings.index(jp+'Ｄ')
        self.assertEqual([slot for slot,i in native_slots.items() if i==debug_index],
                         [('r-debug',877,1)])
        swaps = rpw.plan_all(strings,names)
        self.assertEqual(swaps[index], 'Axio Nightbird')
        self.assertNotIn(debug_index, swaps)
        # Replay just this addition in memory. No files or gameplay records
        # are installed/rewritten, and the internal D identifier stays intact.
        root = Path('work/build_0.9.4_ps3_dlc_20261106_r3')
        mapping = json.loads((root/'pairs.json').read_text())
        encoded = dg.encode_mixed(swaps[index],mapping)
        translated,count = rpw.build_grown(original,{index:encoded})
        self.assertEqual(count,1)
        self.assertEqual(len(translated)-len(original),len(encoded)+1)
        old_chunks={c[0]:original[c[2]:c[3]] for c in rpw.chunks(original)}
        new_chunks={c[0]:translated[c[2]:c[3]] for c in rpw.chunks(translated)}
        self.assertEqual(new_chunks['j-string'],old_chunks['j-string']+encoded+b'\0')
        stride=rpw.pointer_columns(original)['robot'][0]
        allowed=set()
        for col in (2,3):
            at=(877*stride+col)*4
            allowed.update(range(at,at+4))
            self.assertEqual(struct.unpack_from('<I',new_chunks['robot'],at)[0],len(old_chunks['j-string']))
        for name,old in old_chunks.items():
            if name=='j-string':continue
            new=new_chunks[name]
            if name=='robot':
                self.assertTrue(all(a==b or i in allowed for i,(a,b) in enumerate(zip(old,new))))
            else:self.assertEqual(old,new,name)
        widths = {int(k):v for k,v in json.loads((root/'widths.json').read_text()).items()}
        from intermission_layout import ink
        self.assertLess(ink('Axio Nightbird',mapping,widths,28),400)


if __name__=='__main__': unittest.main()
