"""Context-specific Ashura pronouns, not a global gender replacement rule."""
import hashlib
from pathlib import Path
import unittest

import localization
from cpk import CPK
import zukan


class AshuraContextTests(unittest.TestCase):
    def setUp(self):
        self.catalog=localization.Catalog(Path(__file__).resolve().parents[1])

    def test_biography_sources_match_original_member_and_keep_ids(self):
        archive=CPK('work/lib/MTZKN_PT.CPK')
        raw=archive.read(next(e for e in archive.files if e['id']==214))
        native=zukan.parse(raw)
        self.assertEqual(native['CHFN'],'あしゅら男爵')
        for suffix,field in (('r_1d6eea4e51c81aac','DSCR'),('r_eabd4c855c146340','DSC2')):
            row=self.catalog.definition('library.pt_200:'+suffix)
            self.assertEqual(row['source_status'],'available')
            self.assertEqual(row['source'],native[field])
            self.assertEqual(row['context']['source_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(row['context']['field'],field)

    def test_recollection_distinguishes_pair_from_formed_ashura(self):
        text=self.catalog.text('library.pt_200:r_eabd4c855c146340')
        self.assertIn('caused Tristan and Isolde each to lose half of their body',text)
        self.assertNotIn('caused him to lose half his body',text)
        self.assertIn('he resolved to rebel',text)
        self.assertIn('cannot take his own life',text)

    def test_dialogue_keeps_established_singular_and_plural_referents(self):
        text=self.catalog.text('stage0073_04:r_6fd86c96891ea942')
        self.assertIn("he's on\n　his last legs",text)
        text=self.catalog.text('stage0018_04:r_3599f0a4343fd95c')
        self.assertIn('they were a married couple',text)
        self.assertIn('remade them into that form',text)
        text=self.catalog.text('stage0073_04:r_0ebc5a6f1e0f81bf')
        self.assertIn('Tristan and Isolde\n　can fulfill their true purpose',text)

    def test_neutral_stage18_references_use_personal_pronouns(self):
        expected={
            'r_d1ec2522c87c361d': "He's a survivor",
            'r_3bc7834a5bf3ee76': 'he found out Dr. Hell had been deceiving him',
            'r_366814efdc8b5800': "that doesn't make him an ally, does it...",
            'r_9be1a4c10bb62515': 'He and $$甲児$$, well, call them archenemies.',
        }
        for suffix,phrase in expected.items():
            self.assertIn(phrase,self.catalog.text('stage0018_04:'+suffix))


if __name__=='__main__':
    unittest.main()
