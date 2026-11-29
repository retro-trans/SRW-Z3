"""Build an untranslated merged 1.02 disc control, dry-run by default.

Uses original disc identity/trophies, official updated content, and the existing
debug-SELF wrapper. This is a local boot control, never an English release.
"""
import argparse
import json
from pathlib import Path
import struct

import build_dual_0614 as b
import preserved_iso
from update102_map import UPDATE_SHA

c, d = b.c, b.d
ROOT = c.ROOT
UPDATE = ROOT/'work/output/rpcs3-update-102-test-20261129/installed-update-102'
ELF = ROOT/'work/ps3_update102_port/EBOOT.elf'


def disc_sfo(data):
    out = bytearray(data)
    keys, values, count = struct.unpack_from('<III', out, 8)
    found = False
    for i in range(count):
        ko, fmt, length, maximum, offset = struct.unpack_from('<HHIII', out, 20+i*16)
        key = bytes(out[keys+ko:]).split(b'\0', 1)[0]
        if key == b'APP_VER':
            assert bytes(out[values+offset:values+offset+length]) == b'01.00\0'
            out[values+offset:values+offset+length] = b'01.02\0'
            found = True
    assert found
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=ROOT/'work/output/ps3-0.9.9-update102-control')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args(); out = a.out.resolve()
    c.require(ROOT/'work/output' in out.parents and not out.exists(), 'Need new local output')
    c.require(c.digest(b.ORIGINAL) == b.ORIGINAL_SHA, 'Unexpected source ISO')
    c.require(c.digest(ELF) == UPDATE_SHA, 'Unexpected update ELF')
    c.require(c.digest(b.FSELF) == d.FSELF_SHA256, 'Unexpected wrapper tool')
    receipt = json.loads((UPDATE.parent/'update-files.json').read_text())['files']
    replacements = {}
    for name, expected in receipt.items():
        path = UPDATE/name
        c.require(path.stat().st_size == expected['size'] and c.digest(path) == expected['sha256'],
                  'Update changed: '+name)
        if name.startswith('USRDIR/'):
            replacements['/PS3_GAME/'+name] = path
    inventory, primary = c.read_inventory(b.ORIGINAL)
    c.require(set(replacements) <= set(inventory), 'Update introduces unexpected paths')
    original_self = b.read_member(b.ORIGINAL, inventory[d.EBOOT])
    original_sfo = b.read_member(b.ORIGINAL, inventory['/PS3_GAME/PARAM.SFO'])
    sfo = disc_sfo(original_sfo)
    print('Control: 155 official USRDIR files, disc APP_VER 01.02; original disc/trophy identity.')
    print('Native update ELF with existing wrapper; no translation and no installation.')
    print('Output:', out, flush=True)
    if not a.write:
        print('DRY RUN: no writes'); return
    out.mkdir()
    wrapped, wrapper_report = d.wrap(ELF, original_self, b.FSELF, out/'generated-self.bin')
    assert b.rpc_decode(wrapped) == ELF.read_bytes()
    (out/'EBOOT.BIN').write_bytes(wrapped)
    (out/'PARAM.SFO').write_bytes(sfo)
    replacements[d.EBOOT] = out/'EBOOT.BIN'
    replacements['/PS3_GAME/PARAM.SFO'] = out/'PARAM.SFO'
    expected = {}
    with b.ORIGINAL.open('rb') as stream:
        for name, entry in inventory.items():
            expected[name] = d.info(replacements[name]) if name in replacements else dict(
                bytes=entry['size'], sha256=c.bounded_hash(stream,entry['lba']*2048,entry['size']))
    image = preserved_iso.write(out/'SRW-Z3-0.9.9-update102-Japanese-control.iso',
                               b.ORIGINAL, inventory, primary, replacements, expected)
    report = dict(schema=1, development_version='0.9.9', application_version='01.02',
                  kind='untranslated-merged-update-boot-control', image=image,
                  source_sha256=b.ORIGINAL_SHA, update_elf_sha256=UPDATE_SHA,
                  wrapper=wrapper_report, files=expected, rpcs3_tested=False,
                  hardware_tested=False, released=False)
    (out/'CONTROL_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified control ISO:', image, flush=True)


if __name__ == '__main__':
    main()
