"""Reported Go spelling and native deployment-word cells; no game build."""
import json
from pathlib import Path
import re
import struct
import sys
import unittest

from cpk import CPK
import localization
import trader_art
import trdata
from attack_heading import morton

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'platforms/vita'))
from category_port import Port
import menu_followup_art
from scene_art import Page

FONT='E:/RPCS3/dev_flash/data/font/SCE-PS3-RD-B-LATIN.TTF'
QUADS=(0x4b5f8,0x4b648)


class GoSortieTests(unittest.TestCase):
    def test_shared_character_names_and_battle_references(self):
        cat=localization.Catalog()
        for mid in ('glossary:r_c80e9c2d2b34271f',
                    'library.pt_160:r_364f8ab36b79009a',
                    'library.rt_120:r_364f8ab36b79009a'):
            self.assertEqual(cat.definition(mid)['source'],'號')
            self.assertEqual(cat.text(mid),'Go')
        trdata.use_glossary(str(ROOT/'analysis/glossary.json'))
        self.assertEqual(trdata._ex('$$號$$'),'Go')
        self.assertEqual(cat.legacy('translation/voice_210.json')['pilots'],['Go'])
        for p in (ROOT/'localization/locales/en').glob('*.json'):
            for mid,row in json.loads(p.read_text('utf-8'))['messages'].items():
                self.assertIsNone(re.search(r'\bGou\b',row.get('text') or ''),mid)

    def test_ps3_native_split_cells_and_byte_isolation(self):
        k=CPK(str(ROOT/'work/orig/AIDDATAPACK.CPK'))
        raw=k.read(next(e for e in k.files if e['id']==1))
        ui=k.read(next(e for e in k.files if e['id']==0))
        changed=trader_art.apply(raw,FONT)
        trader_art.verify(raw,changed,FONT)
        self.assertEqual(trader_art.SORTIE_WORDS,['Deploy','N/A'])
        start=struct.unpack_from('>I',raw,16)[0]
        for (x0,y0,x1,y1),word,p in zip(trader_art.SORTIE_RECTS,trader_art.SORTIE_WORDS,QUADS):
            expected=trader_art.tile(word,72,40,30,FONT)
            box=expected.getchannel('A').getbbox()
            self.assertGreaterEqual(box[0],4);self.assertLessEqual(box[2],68)
            self.assertLessEqual(box[3],36)
            for i,(u,v) in enumerate((((x0+x1)/2,108),(x0,88),(x1,88),(x1,128),(x0,128))):
                self.assertEqual(struct.unpack_from('>ff',ui,p+i*16+8),(u/512,v/512))
            for y in range(40):
                for x in range(72):
                    at=start+4*morton(x0+x,y0+y)
                    r,g,b,a=expected.getpixel((x,y))
                    self.assertEqual(changed[at:at+4],bytes((a,r,g,b)))
        corrupt=bytearray(raw);corrupt[start+4*morton(296,88)]^=1
        with self.assertRaisesRegex(AssertionError,'Deployment word source changed'):
            trader_art.apply(corrupt,FONT)

    def test_vita_native_split_cells_and_palette_preservation(self):
        import startup_art
        port=Port();archive=port.cpk(startup_art.ARCHIVE)
        raw=archive.read(next(e for e in archive.files if e['id']==1))
        ui=archive.read(next(e for e in archive.files if e['id']==0))
        changed,audit=menu_followup_art.apply(raw,port.catalog)
        page=Page(raw,0,0);expected=bytearray(raw);allowed=set()
        for rect,word,p in zip(trader_art.SORTIE_RECTS,trader_art.SORTIE_WORDS,QUADS):
            x0,y0,x1,y1=rect
            tile=trader_art.tile(word,72,40,30,str(startup_art.FONT))
            page.paint(expected,(x0,y0,72,40),tile,allowed)
            for i,(u,v) in enumerate((((x0+x1)/2,108),(x0,88),(x1,88),(x1,128),(x0,128))):
                self.assertEqual(struct.unpack_from('<ff',ui,p+i*16+8),(u/512,v/512))
        self.assertTrue(allowed)
        for at in allowed:self.assertEqual(changed[at],expected[at])
        self.assertEqual(changed[192+4*262144:],raw[192+4*262144:])
        self.assertEqual({row['text'] for row in audit['rows'] if row['page']==0
                          and row['rectangle'][:2] in ((296,88),(368,88))},{'Deploy','N/A'})


if __name__=='__main__':unittest.main()
