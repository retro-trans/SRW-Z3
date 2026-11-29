"""Read-only address correspondence audit for the pinned PS3 1.02 port.

This finds candidate correspondence, not permission to overwrite instructions.
Every consumer must independently verify the original bytes/relocations.
Dry-run prints coverage; --write stores a hash-bound map under work/ only.
"""
import argparse
import bisect
import difflib
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
BASE_SHA = 'd9b198be47421c7fd8725015ef23ea20e327d0b042234516b3d48ea56415f959'
UPDATE_SHA = '12882b73ff44e7005b8f2e0ec2644fecdbf832b5ce9ff880664c010a1321f672'


def sections(blob):
    offset = struct.unpack_from('>Q', blob, 40)[0]
    size, count = struct.unpack_from('>HH', blob, 58)
    assert size == 64 and count == 32
    return [struct.unpack_from('>IIQQQQIIQQ', blob, offset + i * size)
            for i in range(count)]


def normalize(blob, code, pointers=None):
    out = bytearray(blob)
    for pos in range(0, len(blob) - 3, 4):
        w = struct.unpack_from('>I', blob, pos)[0]
        op = w >> 26
        if code:
            if op == 18: w &= 0xfc000003
            elif op == 16: w &= 0xffff0003
            elif op in (14, 15) or (op in range(32, 64) and (w >> 16) & 31 == 2):
                w &= 0xffff0000
        elif pointers is not None and 0x10000 <= w < 0xc00000:
            w = pointers(w)
        struct.pack_into('>I', out, pos, w)
    return bytes(out)


def correspondence(a, b, code, pointers=None):
    """Unique normalized anchors, monotone chain, then local exact token diff."""
    na, nb = normalize(a, code), normalize(b, code, pointers)
    width = 32
    wanted = {}
    for i in range(0, len(na) - width + 1, width):
        key = na[i:i + width]
        wanted[key] = i if key not in wanted else None
    hits = {}
    for j in range(0, len(nb) - width + 1, 4):
        key = nb[j:j + width]
        if wanted.get(key) is not None:
            hits[key] = j if key not in hits else None
    pairs = sorted((i, hits[key]) for key, i in wanted.items()
                   if i is not None and hits.get(key) is not None)
    tails, indexes, prev = [], [], []
    for k, (i, j) in enumerate(pairs):
        n = bisect.bisect_left(tails, j)
        prev.append(indexes[n - 1] if n else -1)
        if n == len(tails): tails.append(j); indexes.append(k)
        else: tails[n] = j; indexes[n] = k
    chain = []
    k = indexes[-1] if indexes else -1
    while k >= 0:
        chain.append(pairs[k]); k = prev[k]
    chain.reverse()
    # Discard overlapping anchors; each accepted anchor has a unique match.
    accepted = []
    for i, j in chain:
        if not accepted or (i >= accepted[-1][0] + width and j >= accepted[-1][1] + width):
            accepted.append((i, j))
    runs = []
    def gap(ai, bi, aj, bj):
        aa, bb = na[ai:aj], nb[bi:bj]
        if aa == bb:
            if aa: runs.append((ai, bi, len(aa)))
        elif max(len(aa), len(bb)) <= 4096:
            at = [aa[x:x + 4] for x in range(0, len(aa), 4)]
            bt = [bb[x:x + 4] for x in range(0, len(bb), 4)]
            for m in difflib.SequenceMatcher(None, at, bt, autojunk=False).get_matching_blocks():
                if m.size: runs.append((ai + m.a * 4, bi + m.b * 4, m.size * 4))
    ai = bi = 0
    for i, j in accepted:
        gap(ai, bi, i, j)
        runs.append((i, j, width))
        ai, bi = i + width, j + width
    gap(ai, bi, len(a), len(b))
    merged = []
    for i, j, size in sorted(runs):
        size = min(size, len(a) - i, len(b) - j)
        if merged and merged[-1][0] + merged[-1][2] == i and merged[-1][1] + merged[-1][2] == j:
            old = merged[-1]; merged[-1] = (old[0], old[1], old[2] + size)
        else: merged.append((i, j, size))
    return merged


def build(base, update):
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    assert hashlib.sha256(update).hexdigest() == UPDATE_SHA
    rows, coverage = [], []
    code_rows = {}
    for iteration in range(3):
        reverse = sorted((j, i, size) for i, j, size in rows)
        starts = [r[0] for r in reverse]
        def pointer(va):
            off = va - 0x10000
            k = bisect.bisect_right(starts, off) - 1
            if k >= 0:
                j, i, size = reverse[k]
                if off < j + size: return va + i - j
            return va
        rows, coverage = [], []
        for index, (old, new) in enumerate(zip(sections(base), sections(update))):
            if not old[3] or old[1] == 8 or not old[5]: continue
            a, b = base[old[4]:old[4] + old[5]], update[new[4]:new[4] + new[5]]
            code = bool(old[2] & 4)
            if code and index in code_rows: runs = code_rows[index]
            else: runs = correspondence(a, b, code, pointer if iteration else None)
            if code: code_rows[index] = runs
            rows.extend([old[4] + i, new[4] + j, size] for i, j, size in runs)
            coverage.append(dict(section=index, source_bytes=len(a),
                                 mapped_bytes=sum(r[2] for r in runs), runs=len(runs)))
    return dict(schema=1, base_sha256=BASE_SHA, update_sha256=UPDATE_SHA,
                kind='candidate-correspondence-not-validated-relocations',
                coverage=coverage, ranges=sorted(rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', type=Path, default=ROOT/'work/EBOOT_dec.elf')
    ap.add_argument('--update', type=Path, default=ROOT/'work/ps3_update102_port/EBOOT.elf')
    ap.add_argument('--out', type=Path, default=ROOT/'work/ps3_update102_port/address-map.json')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    report = build(a.base.read_bytes(), a.update.read_bytes())
    print(json.dumps(report['coverage'], indent=2), flush=True)
    if a.write:
        assert ROOT/'work' in a.out.resolve().parents and not a.out.exists()
        a.out.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print('Wrote candidate map:', a.out)
    else: print('DRY RUN: no files written; candidate map destination:', a.out)


if __name__ == '__main__':
    main()
