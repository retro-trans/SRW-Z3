"""Build private translated PS3 EDATs against a verified complete game build.

Dry-run by default. Retains content IDs, local-license type and original
non-text members; no installation, account changes or publication here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile

import check_jigoku_dlc
import check_stage
from cpk import CPK
import cpkpatch
import jigoku_dlc_runtime as runtime
import localization
import patch_lua
import terms
import jigoku_edat

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory():
    items = localization.read_json(ROOT / 'work/dlc/jigoku/inventory.json')
    expected = {'JP0700-NPJB00520_00-SRWZ3OF1DLC%05d' % n
                for n in list(range(301, 325)) + list(range(327, 332))}
    if len(items) != 29 or {i['content_id'] for i in items} != expected:
        raise ValueError('DLC package inventory mismatch')
    return sorted(items, key=lambda r: r['content_id'])


def preflight(build, output):
    if output.exists():
        raise ValueError('DLC output must be new')
    manifest = localization.read_json(build / 'build_manifest.json')
    if not manifest.get('ui_regression_checks') or manifest.get('platform') != 'ps3':
        raise ValueError('Not a validated complete PS3 source build')
    for name in ('EBOOT.BIN', 'TPACKPS3.CPK', 'pairs.json', 'widths.json'):
        if digest(build / name) != manifest['files'][name]['sha256']:
            raise ValueError('Game build file hash mismatch: ' + name)
    import shared_content
    if shared_content.revision() != manifest['shared_content']:
        raise ValueError('Source changed since game build; do not mix builds')
    cat = localization.Catalog()
    binding = localization.read_json(ROOT / 'platforms/ps3/dlc_jigoku.json')
    _, pending = check_jigoku_dlc.coverage(binding, cat)
    if pending:
        raise ValueError('Incomplete DLC source coverage')
    assert check_stage.widths_ready()
    for member in binding['members']:
        check_jigoku_dlc.verify_member(member, cat)
    runtime.check_source()
    for item in inventory():
        cid = item['content_id']
        archive = ROOT / 'work/downloads/ps3_dlc_20261106/Z3.1-Jigoku-hen' / item['archive']
        with zipfile.ZipFile(archive) as z:
            if len(z.read(cid + '.rap')) != 16:
                raise ValueError('Wrong license size: ' + cid)
        source = ROOT / 'work/dlc/jigoku' / cid
        edats = list(source.glob('USRDIR/DLC/*.EDAT'))
        if len(edats) != 1:
            raise ValueError('Unexpected EDAT payload: ' + cid)
        raw = edats[0].read_bytes()
        if raw[:4] != b'NPD\0' or struct.unpack_from('>3I',raw,4) != (4,2,0):
            raise ValueError('Unexpected DLC EDAT format')
        if raw[16:64].rstrip(b'\0').decode() != cid:
            raise ValueError('EDAT content ID mismatch')
    print('PASS preflight: 29 DLC packages, 53 members, complete game ' + manifest['version'], flush=True)
    return manifest, cat, binding


def package(build, output, manifest, cat, binding):
    output.mkdir(parents=True)
    npdata = str(ROOT / 'work/make_npdata.exe')
    idx = terms.index(cat.legacy('analysis/glossary.json'))
    serialized = localization.read_json(build / 'pairs.json')
    mapping = {(k if len(k) == 1 else tuple(k)):v for k,v in serialized.items()}
    by_stage = {}
    for m in binding['members']:
        stage = Path(m['source']).parent.name
        by_stage.setdefault(stage, []).append(m)
    payload = output / 'NPJB00520'; payload.mkdir()
    licenses = output / 'licenses'; licenses.mkdir()
    scratch = output / 'members'; scratch.mkdir()
    report = []
    with tempfile.TemporaryDirectory(prefix='z3_dlc_verify_') as temp:
        for item in inventory():
            cid = item['content_id']; stage = 'DLC' + cid[-4:]
            source = ROOT/'work/dlc/jigoku'/cid
            archive = ROOT/'work/downloads/ps3_dlc_20261106/Z3.1-Jigoku-hen'/item['archive']
            with zipfile.ZipFile(archive) as z:
                (licenses/(cid+'.rap')).write_bytes(z.read(cid+'.rap'))
            rap = licenses/(cid+'.rap')
            original_edat = source/'USRDIR/DLC'/(stage+'.EDAT')
            source_cpk = ROOT/'work/dlc/jigoku_source'/(stage+'.cpk')
            native = original_edat.read_bytes()
            if jigoku_edat.decode(native,rap.read_bytes()) != source_cpk.read_bytes():
                raise ValueError('Original EDAT authentication/source mismatch: '+stage)
            original = CPK(str(source_cpk)); replacements = {}
            for member in by_stage[stage]:
                ident = int(member['group'].rsplit('_',1)[1])
                rows = cat.dialogue_records(member['group'])
                for row in rows:
                    row['en'] = terms.expand(row['en'],idx)
                data = patch_lua.patch((ROOT/member['source']).read_bytes(),rows,mapping)
                dest = scratch/('%s_%02d.lua' % (stage,ident)); dest.write_bytes(data)
                replacements[ident] = str(dest)
            if stage <= 'DLC0324':
                raw = original.read(next(f for f in original.files if f['id']==7))
                dest = scratch/(stage+'_07.bin'); dest.write_bytes(runtime.patch_narration(stage,raw))
                replacements[7] = str(dest)
            cpk = scratch/(stage+'.cpk')
            cpkpatch.build(str(source_cpk),str(cpk),replacements)
            cpkpatch.validate_itoc(cpk.read_bytes())
            rebuilt = CPK(str(cpk))
            if [f['id'] for f in rebuilt.files] != [f['id'] for f in original.files]:
                raise ValueError('DLC member identities changed')
            for old,new in zip(original.files,rebuilt.files):
                expected = Path(replacements[old['id']]).read_bytes() if old['id'] in replacements else original.read(old)
                if rebuilt.read(new)!=expected:
                    raise ValueError('DLC member readback failed')
            target = payload/'USRDIR/DLC'/(stage+'.EDAT'); target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(jigoku_edat.encode(native,cpk.read_bytes(),rap.read_bytes()))
            if not target.is_file():
                raise ValueError('EDAT encryption failed: '+stage)
            wrapped=target.read_bytes()
            if wrapped[:128]!=native[:128]:
                raise ValueError('EDAT version/license/content/developer identity changed: '+stage)
            verify = scratch/(stage+'.roundtrip.cpk')
            subprocess.run([npdata,'-d',str(target),str(verify),'0',str(rap)],cwd=temp,capture_output=True,check=True)
            if digest(cpk)!=digest(verify):
                raise ValueError('EDAT decrypt roundtrip failed: '+stage)
            # A normal sequence of addon PKG installations overwrites these
            # shared metadata/artwork files; retain deterministic last-package
            # metadata while installing every distinct EDAT.
            for file in source.iterdir():
                if file.is_file():
                    shutil.copyfile(file,payload/file.name)
            report.append(dict(content_id=cid,stage=stage,edat_sha256=digest(target),cpk_sha256=digest(cpk),source_edat_sha256=digest(original_edat),changed_members=sorted(replacements)))
            print('PASS '+stage+': all members verified; licensed EDAT roundtrip matches',flush=True)
    files={str(p.relative_to(output)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':digest(p)}
           for root in (payload,licenses) for p in root.rglob('*') if p.is_file()}
    receipt=dict(schema=1,version=manifest['version'],game_manifest_sha256=digest(build/'build_manifest.json'),
                 shared_content=manifest['shared_content'],packages=report,files=files,
                 runtime_tested=False,installed=False,private_local_only=True)
    (output/'dlc_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print('COMPLETE: private local DLC candidate; no installation or runtime claim.',flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--write',action='store_true')
    a=ap.parse_args(); build=a.build.resolve(); output=a.out.resolve()
    manifest,cat,binding=preflight(build,output)
    if a.write:
        package(build,output,manifest,cat,binding)
    else:
        print('DRY RUN: no package, installed files or licenses changed.')


if __name__=='__main__':
    main()
