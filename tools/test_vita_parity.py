"""Source-only PS3/Vita parity regressions; no CPK/ZIP/game writes."""
import sys
import struct
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'platforms/vita'))
from category_port import Port,encoded
import ending_port,ending_cards,ending_teaser,ui_text,ui_layout,parity_widgets,battle_art
from scene_art import Page


class ParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port=Port()
        archive=cls.port.cpk(ui_layout.ARCHIVE)
        cls.ui=archive.read(next(e for e in archive.files if e['id']==0))

    def test_staff_all_rows_and_original_cp932_aliases(self):
        hooks,audit=ending_port.credit_hooks(self.port)
        self.assertEqual(audit['rows'],646)
        self.assertEqual(len(hooks),617)
        archive=self.port.cpk(ending_port.CREDIT_ARCHIVE)
        raw=archive.read(next(e for e in archive.files if e['id']==16))
        for n in (106,264):
            key=raw[20+n*110:20+n*110+80].split(b'\0')[0]
            self.assertNotEqual(key,key.decode('cp932').encode('cp932'))
            self.assertIn(key,hooks)
        self.assertEqual(raw,archive.read(next(e for e in archive.files if e['id']==16)))

    def test_all_teaser_blocks_keep_native_metadata_and_anchor_fades(self):
        archive=self.port.cpk(ending_port.ARCHIVE)
        total=0
        for member in ending_port.SOURCES:
            raw=archive.read(next(e for e in archive.files if e['id']==member))
            changed,audit=ending_port.apply(raw,member);total+=audit['blocks']
            found,pages=ending_port.quads(raw,member)
            anchors=({(0,*v) for v in ending_teaser.ANCHORS} if member==326 else
                     {v for _,v,_,_ in ending_cards.BLOCKS[member]})
            restored=bytearray(changed)
            for page in pages:
                restored[page.start:page.start+page.w*page.h]=raw[page.start:page.start+page.w*page.h]
                self.assertEqual(changed[page.pal:page.pal+1024],raw[page.pal:page.pal+1024])
            for pos,uv in found:
                if uv in anchors:
                    self.assertEqual(changed[pos-40:pos-16],raw[pos-40:pos-16])
                    for a,b in ((pos-16,pos),(pos+2,pos+10),(pos+14,pos+16)):
                        restored[a:b]=raw[a:b]
                else:
                    self.assertEqual(changed[pos-40:pos-24],bytes(16))
                    restored[pos-40:pos-24]=raw[pos-40:pos-24]
            self.assertEqual(restored,raw)
            with self.assertRaises(ValueError):ending_port.apply(changed,member)
        self.assertEqual(total,16)

    def test_battle_atlas_only_declared_pixels_and_nine_rectangles(self):
        archive=self.port.cpk(battle_art.ARCHIVE);raw=archive.read(archive.files[0])
        changed,audit=battle_art.apply(raw);restored=bytearray(changed)
        shared=battle_art.shared
        for tex,rect in list(shared.RECTS.items())+[(i,r) for i,r,_,_ in shared.ACTION_RECTS]:
            page=Page(raw,battle_art.GXT,tex);x,y,w,h=rect
            for yy in range(y,y+h):
                for xx in range(x,x+w):
                    p=page.address(xx,yy);restored[p]=raw[p]
        for p,_,_,_ in shared.BANNER_PIECES:restored[p:p+16]=raw[p:p+16]
        self.assertEqual(restored,raw)
        self.assertEqual(audit['action_surfaces'],10)
        with self.assertRaises(ValueError):battle_art.apply(changed)

    def test_training_aliases_preserve_controls_and_numeric_rows(self):
        changed,audit=ui_layout.apply(self.ui,self.port)
        for row in parity_widgets.bindings(self.ui,self.port):
            p=row['pointer'];s=row['alias'].encode()+b'\0'
            self.assertEqual(changed[p:p+len(s)],s)
            off=row['record'];self.assertEqual(changed[off:off+32],self.ui[off:off+32])
            self.assertLessEqual(row['width'],row['budget'])
        for off in (0xB6374,0xB6154,0xB6174,0xB6194):
            self.assertEqual(changed[off:off+32],self.ui[off:off+32])
        native=ui_layout.records(self.ui)
        for off in parity_widgets.BLANKS:self.assertEqual(changed[native[off][0]],0)
        # Already supported native semantic cells must not regress to Japanese
        # or expanded Latin labels that overflow this two-cell value column.
        compact=encoded(self.port.catalog.text('ui_hook:r_719e897304ec42d4'),self.port.mapping)
        for off in (0x9A4D4,0xADF74,0xB70D4,0xB84F4):
            ptr,jp=native[off]
            self.assertEqual(changed[ptr:ptr+len(compact)],compact)

    def test_demo_and_berserk_preserve_native_palettes_and_all_other_bytes(self):
        import demo_berserk_art as art
        archive=self.port.cpk(art.DEMO_ARCHIVE)
        for entry in archive.files:
            raw=archive.read(entry);out,audit=art.demo_apply(raw,entry['id'])
            restored=bytearray(out)
            for texture in range(6):
                page=Page(raw,0x60,texture)
                restored[page.start:page.start+1280*64]=raw[page.start:page.start+1280*64]
                self.assertNotEqual(out[page.start:page.start+1280*64],raw[page.start:page.start+1280*64])
            self.assertEqual(restored,raw)
            with self.assertRaises(ValueError):art.demo_apply(out,entry['id'])
        archive=self.port.cpk(art.BERSERK_ARCHIVE)
        raw=archive.read(next(e for e in archive.files if e['id']==307))
        out,audit=art.berserk_apply(raw);restored=bytearray(out)
        page=Page(raw,art.BERSERK_GXT,0)
        for y in range(8,80):
            for x in range(512):
                at=page.address(x,y);restored[at]=raw[at]
        self.assertEqual(restored,raw)
        self.assertNotEqual(out,raw)
        rendered=Page(out,art.BERSERK_GXT,0).image()
        expected=art.berserk.lettering(str(art.FONT))
        for y in range(72):
            for x in range(512):
                if expected.getpixel((x,y))[3]==0:
                    self.assertEqual(rendered.getpixel((x,y+8)),(0,0,0,0))
        with self.assertRaises(ValueError):art.berserk_apply(out)

    def test_real_combined_text_keys_and_safe_exclusions(self):
        captured=[]
        original=ui_text.table
        def capture(rows):
            captured.append(rows.copy());return original(rows)
        with mock.patch.object(ui_text,'table',side_effect=capture):
            candidate,audit=ui_text.prepare(self.port)
        rows=captured[0]
        # Adding PS3 families must retain all existing Vita keys and wording.
        import parity_text
        with mock.patch.object(ui_text,'GROUPS',tuple(g for g in ui_text.GROUPS if g not in ui_text.PARITY_GROUPS)), \
             mock.patch.object(parity_text,'hooks',return_value=({},{})), \
             mock.patch.object(parity_widgets,'hooks',return_value={}), \
             mock.patch.object(ui_text,'table',side_effect=capture):
            ui_text.prepare(self.port)
        for key,value in captured[-1].items():
            self.assertIn(key,rows)
            self.assertEqual(rows[key],value,key)
        for jp,en in (('移動力＋１、ＥＮ回復（小）を得る。','Move +1, gains EN Regen (S).'),
                      ('１．ミケーネ神登場から２ターン後の味方フェイズを迎える。',
                       '1. Player Phase 2 turns after the Mycenaean God appears.'),
                      ('所持ＰＰ','PP Held'),('必要ＰＰ','PP Cost'),('残りＰＰ','PP Left'),
                      ('強化パーツ装備数のスロットです。パーツを装備すると点灯します。',
                       __import__('key_help_labels').SLOT_HELP_EN)):
            self.assertEqual(rows[jp.encode('cp932')],encoded(en,self.port.mapping),jp)
        objective='1. Player Phase 2 turns after the Mycenaean God appears.'
        self.assertLess(sum(self.port.widths[c] for c in objective)*28/32,850)
        for n in (106,264):
            archive=self.port.cpk(ending_port.CREDIT_ARCHIVE)
            raw=archive.read(next(e for e in archive.files if e['id']==16))
            self.assertIn(raw[20+n*110:20+n*110+80].split(b'\0')[0],rows)
        self.assertNotIn(b'%s',rows)
        self.assertNotIn('チー'.encode('cp932'),rows)
        self.assertNotIn('機～'.encode('cp932'),rows)
        self.assertNotIn('????'.encode(),rows)
        self.assertGreater(audit['ps3_parity']['mission_messages'],100)
        self.assertEqual(audit['ps3_parity']['chapter_narration']['rows'],13)
        import narration_parity,unlock_reports,trader_upgrade_text,record_screen_labels
        for jp,en in narration_parity.hooks(self.port)[0].items():
            self.assertEqual(rows[jp],en)
        for jp,en in record_screen_labels.TARGETS.items():
            self.assertEqual(rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        for jp,en in {**unlock_reports.CONDITIONS,**trader_upgrade_text.hooks()}.items():
            if jp.startswith('『'):
                self.assertEqual(rows[jp.encode('cp932')],encoded(en,self.port.mapping))
        self.assertIn('Ｄトレーダーにて「アサルトブースター」発売！'.encode('cp932'),rows)
        from test_vita_ui_text import UiHookTests
        machine=UiHookTests()
        last=max(rows,key=lambda key:(ui_text.hash_key(key),key))
        self.assertEqual(machine.invoke(rows,last)[0],rows[last])
        self.assertEqual(machine.invoke(rows,b'untranslated-sentinel')[0],b'untranslated-sentinel')
        self.assertGreater(len(candidate),0)


if __name__=='__main__':unittest.main()
