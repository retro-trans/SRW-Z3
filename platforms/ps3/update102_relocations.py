"""Derive and audit candidate native address relocations for the 1.02 port.

Read-only: this does not produce or modify an executable. Instruction-derived
references supplement the candidate section map; ambiguous references fail.
"""
import bisect
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct

from update102_map import ROOT, BASE_SHA, UPDATE_SHA


def word(blob, offset):
    return struct.unpack_from('>I', blob, offset)[0]


def signed(n, bits=16):
    return (n ^ (1 << (bits - 1))) - (1 << (bits - 1))


class Relocations:
    def __init__(self, base, update, report):
        assert hashlib.sha256(base).hexdigest() == report['base_sha256'] == BASE_SHA
        assert hashlib.sha256(update).hexdigest() == report['update_sha256'] == UPDATE_SHA
        self.base, self.update = base, update
        self.ranges = report['ranges']
        self.starts = [r[0] for r in self.ranges]
        self.refs = defaultdict(set)
        self.evidence = defaultdict(list)
        # Native instruction pairs reveal global/TLS/BSS references that have
        # no bytes in the file and therefore cannot be matched by raw content.
        for old, new, size in self.ranges:
            if not 0x230 <= old < 0x606fd8:
                continue
            for off in range(old, min(old + size, 0x606fd8), 4):
                target = new + off - old
                a, b = word(base, off), word(update, target)
                op, ra = a >> 26, (a >> 16) & 31
                if a & 0xffff0000 == b & 0xffff0000 and ra == 2 and (
                        op == 14 or 32 <= op <= 55 or op in (58, 62)):
                    mask = 0xfffc if op in (58, 62) else 0xffff
                    self.add(0x7dd920 + signed(a & mask),
                             0x7dd9f8 + signed(b & mask), off + 0x10000, 'toc')
                # Adjacent lis + ori/addi/load: do not infer across branches
                # or register writes. Other forms remain unresolved for review.
                if op == 15 and ra == 0 and a & 0xffff0000 == b & 0xffff0000:
                    if off + 8 > old + size:
                        continue
                    c, d = word(base, off + 4), word(update, target + 4)
                    reg, op2 = (a >> 21) & 31, c >> 26
                    if c & 0xffff0000 != d & 0xffff0000:
                        continue
                    if op2 == 24 and (c >> 21) & 31 == reg:
                        av, bv = (a & 0xffff) << 16 | c & 0xffff, (b & 0xffff) << 16 | d & 0xffff
                    elif (op2 == 14 or 32 <= op2 <= 55 or op2 in (58, 62)) and (c >> 16) & 31 == reg:
                        mask = 0xfffc if op2 in (58, 62) else 0xffff
                        av = ((a & 0xffff) << 16) + signed(c & mask)
                        bv = ((b & 0xffff) << 16) + signed(d & mask)
                    else:
                        continue
                    if 0x10000 <= av < 0xbfcf80 and 0x10000 <= bv < 0xbfd400:
                        self.add(av, bv, off + 0x10000, 'absolute')

    def add(self, old, new, site, kind):
        self.refs[old].add(new)
        self.evidence[old].append((site, kind, new))

    def candidate(self, va):
        off = va - 0x10000
        k = bisect.bisect_right(self.starts, off) - 1
        if k >= 0:
            i, j, size = self.ranges[k]
            if off < i + size:
                return va + j - i
        return None

    def native(self, va):
        refs = self.refs.get(va, ())
        if len(refs) == 1:
            return next(iter(refs))
        if refs:
            raise ValueError('Ambiguous native reference %#x: %s' % (va, sorted(refs)))
        return self.candidate(va)


def main():
    base = (ROOT/'work/EBOOT_dec.elf').read_bytes()
    update = (ROOT/'work/ps3_update102_port/EBOOT.elf').read_bytes()
    mapping = json.loads((ROOT/'work/ps3_update102_port/address-map.json').read_text())
    r = Relocations(base, update, mapping)
    conflicts = {hex(a): [hex(x) for x in v] for a, v in r.refs.items() if len(v) != 1}
    print(json.dumps(dict(reference_addresses=len(r.refs), conflicts=conflicts), indent=2))
    print('READ ONLY: no executable or map written')


if __name__ == '__main__':
    main()
