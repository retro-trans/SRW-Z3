import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile
import jigoku_edat as edat

ROOT=Path(__file__).resolve().parents[1]


class EdatTests(unittest.TestCase):
    def test_all_originals_authenticate_and_rebuild(self):
        items=json.loads((ROOT/'work/dlc/jigoku/inventory.json').read_text())
        with tempfile.TemporaryDirectory(prefix='z3_edat_test_') as temp:
            temp=Path(temp)
            for item in items:
                cid=item['content_id']; source=next((ROOT/'work/dlc/jigoku'/cid).glob('USRDIR/DLC/*.EDAT'))
                with zipfile.ZipFile(ROOT/'work/downloads/ps3_dlc_20261106/Z3.1-Jigoku-hen'/item['archive']) as z:rap=z.read(cid+'.rap')
                raw=source.read_bytes();plain=edat.decode(raw,rap)
                self.assertEqual(plain,(ROOT/'work/dlc/jigoku_source'/(source.stem+'.cpk')).read_bytes())
                # Cross a block boundary and change length, not merely an
                # identity rewrite. Validate with independent make_npdata too.
                changed=plain+b'\0'*17001
                rebuilt=edat.encode(raw,changed,rap)
                self.assertEqual(rebuilt[:128],raw[:128])
                self.assertEqual(edat.decode(rebuilt,rap),changed)
                target=temp/source.name;target.write_bytes(rebuilt)
                license_path=temp/(cid+'.rap');license_path.write_bytes(rap)
                decoded=temp/(source.stem+'.decoded')
                subprocess.run([str(ROOT/'work/make_npdata.exe'),'-d',str(target),str(decoded),'0',str(license_path)],capture_output=True,check=True)
                self.assertEqual(decoded.read_bytes(),changed)
                damaged=bytearray(rebuilt);damaged[300]^=1
                with self.assertRaises(ValueError):edat.decode(bytes(damaged),rap)
                with self.assertRaises(ValueError):edat.decode(rebuilt,bytes(16))


if __name__=='__main__':unittest.main()
