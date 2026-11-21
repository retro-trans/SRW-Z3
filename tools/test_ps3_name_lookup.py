"""Execute shipped and indexed name lookup in memory; no game build/install."""
import collections
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import digraph
import eboot
import link_identity_geometry as identity
from test_ps3_link_identity import CPU


class CountedCPU(CPU):
    def __init__(self, blob):
        super().__init__(blob)
        self.steps = 0

    def u32(self, address):
        self.steps += 1  # run() fetches each instruction through u32
        return super().u32(address)


def entries(blob):
    segs = eboot._segments(blob)
    at = eboot._off(segs, eboot.NAME_TBL)
    out = []
    while True:
        jp, en = struct.unpack_from('>II', blob, at)
        if not jp:
            return out
        out.append((jp, en))
        at += 8


def indexed(blob):
    fixed = bytearray(blob)
    segs = eboot._segments(fixed)
    eboot.index_name_entries(fixed, segs, entries(blob))
    at = eboot._off(segs, eboot.NAME_STUB)
    code = eboot.name_stub()
    fixed[at:at + len(code)] = code
    at = eboot._off(segs, identity.LOOKUP)
    code = identity.lookup()
    fixed[at:at + len(code)] = code
    eboot.check_name_index(fixed, segs)
    return fixed


class NameLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path('work/output/build_0.9.6_ps3')
        cls.old = (root / 'EBOOT.BIN').read_bytes()
        cls.mapping = json.loads((root / 'pairs.json').read_text())
        cls.new = indexed(cls.old)
        cls.segs = eboot._segments(cls.old)

    def draw(self, blob, raw, count=1, cpu=None, pointer=0x2100000):
        c = cpu if cpu is not None else CountedCPU(blob)
        if cpu is None:
            c.put(eboot.HOOK_JSTATE, bytes(12))
            for r in (4, 5, 6, 8, 9, 10):
                c.r[r] = 0x12340000 + r
            c.lr = 0x12345678
            c.f = [i + .5 for i in range(32)]
        c.put(pointer, raw + b'\0' * 12)
        c.r[3], c.r[7] = pointer, count
        saved = c.r[:], c.f[:], c.lr
        c.run(eboot.NAME_SITE, {eboot.NAME_SITE + 4})
        self.assertEqual(c.read(pointer, len(raw) + 1), raw + b'\0')
        for r in [1, 2, 4, 5, 6, 7, 8, 9, 10] + list(range(14, 32)):
            self.assertEqual(c.r[r], saved[0][r], r)
        self.assertEqual((c.f, c.lr), saved[1:])
        self.assertEqual(c.cr[7], count)
        return c.string(c.r[3]), c

    def test_all_entries_keep_flags_pointers_and_matching_priority(self):
        # The original matcher rejects a different first byte before any
        # exact/prefix/joined comparison. Equal per-byte sequences therefore
        # prove priority equivalence for every key, including duplicates.
        def buckets(blob):
            out = collections.defaultdict(list)
            for jp, en in entries(blob):
                out[blob[eboot._off(self.segs, jp)]].append((jp, en))
            return out
        self.assertEqual(buckets(self.old), buckets(self.new))
        self.assertEqual(len(entries(self.old)), 6937)
        eboot.check_name_index(self.new, self.segs)

    def test_exact_prefix_joined_misses_and_encoded_english(self):
        cases = [b'', b'English', b'0', b'9', b'\xff\xff', b'\x81\xff',
                 b'\x82\xff', b'\x83\xff', b'\nunknown']
        cases += [s.encode('cp932') for s in ('ヒビキ', 'キラ', 'アルト', '桂木桂')]
        cases += [digraph.encode_mixed(s, self.mapping)
                  for s in ('Hibiki', 'Kira', 'Alto', 'Kei', '60', '154', '179')]
        rows = entries(self.old)
        for mask in (0, 0x40000000, 0x80000000):
            group = [(j, e) for j, e in rows if e & 0xc0000000 == mask]
            for jp, en in (group[0], group[len(group) // 2], group[-1]):
                raw = bytes(eboot._cstr(self.old, eboot._off(self.segs, jp)))
                cases += [raw, raw + b'X']
                if mask == 0x40000000:
                    # Preserve even byte-split headings, not only CP932-glyph splits.
                    cases.append(b'\0\0'.join(bytes([x]) for x in raw))
        for raw in cases:
            with self.subTest(raw=raw[:16].hex()):
                before, old_cpu = self.draw(self.old, raw)
                after, new_cpu = self.draw(self.new, raw)
                self.assertEqual(after, before)
                self.assertEqual(new_cpu.read(eboot.HOOK_JSTATE, 12),
                                 old_cpu.read(eboot.HOOK_JSTATE, 12))

    def test_zero_count_does_not_read_invalid_subject(self):
        for blob in (self.old, self.new):
            c = CountedCPU(blob)
            c.put(eboot.HOOK_JSTATE, bytes(12))
            c.r[3], c.r[7] = 0xdead0000, 0
            c.run(eboot.NAME_SITE, {eboot.NAME_SITE + 4})
            self.assertEqual(c.r[3], 0xdead0000)

    def test_overlapping_match_modes_and_bucket_edges(self):
        # First-match wins even when a prefix shadows an exact/ joined key;
        # reverse priority as well. Include a real last-byte bucket and an
        # empty table, so neither relies on the shipped table distribution.
        specs = [(b'\x83a', b'prefix', 0x80000000),
                 (b'\x81z', b'other', 0),
                 (b'\x83ab', b'exact', 0),
                 (b'\x83ab', b'joined', 0x40000000),
                 (b'\xff', b'last', 0)]
        for order in (specs, list(reversed(specs)), []):
            old = bytearray(self.old)
            table = eboot._off(self.segs, eboot.NAME_TBL)
            va = eboot.NAME_STR
            for i, (jp, en, flags) in enumerate(order):
                off = eboot._off(self.segs, va)
                data = jp + b'\0' + en + b'\0'
                old[off:off + len(data)] = data
                struct.pack_into('>II', old, table + 8 * i, va, (va + len(jp) + 1) | flags)
                va += len(data)
            struct.pack_into('>II', old, table + 8 * len(order), 0, 0)
            new = indexed(old)
            for raw in (b'\x83a', b'\x83ab', b'\x83abX', b'\x83\0\0ab',
                        b'\x81z', b'\x82z', b'\xff', b'\xffX'):
                self.assertEqual(self.draw(old, raw)[0], self.draw(new, raw)[0])

    def test_mutating_subject_and_joined_followup_keep_old_behavior(self):
        jp, _ = next((j, e) for j, e in entries(self.old) if e & 0x40000000)
        raw = bytes(eboot._cstr(self.old, eboot._off(self.segs, jp)))
        split = raw[:2] + b'\0\0' + raw[2:]
        cpus = []
        for blob in (self.old, self.new):
            _, c = self.draw(blob, split)
            # Draw a later piece without resetting the remembered range.
            result, c = self.draw(blob, raw[2:], cpu=c, pointer=0x2100004)
            self.assertEqual(result, b'')
            result, c = self.draw(blob, b'\x83\xffreplacement', cpu=c)
            self.assertEqual(result, b'\x83\xffreplacement')
            self.assertEqual(c.read(eboot.HOOK_JSTATE, 4), bytes(4))
            cpus.append(c)
        self.assertEqual(cpus[0].read(eboot.HOOK_JSTATE, 12),
                         cpus[1].read(eboot.HOOK_JSTATE, 12))

    def test_lookup_cost_reduced_on_list_like_inputs(self):
        # Deterministic PPC instruction counts, not an FPS estimate.
        fixtures = [(s, digraph.encode_mixed(s, self.mapping))
                    for s in ('Hibiki', 'Kira', 'Alto', 'Kei', '60', '154', '179')]
        fixtures += [('unknown', b'\xff\xff')]
        for label, raw in fixtures:
            old, a = self.draw(self.old, raw)
            new, b = self.draw(self.new, raw)
            self.assertEqual(old, new)
            self.assertLess(b.steps, a.steps // 2, label)
            print(f'{label}: {a.steps} -> {b.steps} PPC instructions')

    def test_exact_geometry_lookup_preserves_names_and_reduces_misses(self):
        cases = [s.encode('cp932') for s in ('ヒビキ', 'キラ', 'アルト', '桂木桂')]
        cases += [digraph.encode_mixed(s, self.mapping) for s in ('Hibiki', '60', '154')]
        cases += [b'English', b'', b'\xff\xff']
        for raw in cases:
            outcomes = []
            for blob in (self.old, self.new):
                c = CountedCPU(blob)
                c.put(0x2100000, raw + b'\0')
                c.r[3], c.r[4], c.lr = 0x2100000, 0x12345678, 0x1234
                saved = c.r[:], c.f[:]
                c.run(identity.LOOKUP, {c.lr})
                for r in [1, 2, 4] + list(range(14, 32)):
                    self.assertEqual(c.r[r], saved[0][r])
                self.assertEqual(c.f, saved[1])
                self.assertEqual(c.lr, 0x1234)
                outcomes.append((c.string(c.r[3]), c.steps))
            self.assertEqual(outcomes[0][0], outcomes[1][0])
            if raw in cases[4:]:
                self.assertLess(outcomes[1][1], outcomes[0][1] // 2)
                print(f'width {raw.hex()}: {outcomes[0][1]} -> {outcomes[1][1]} PPC instructions')

    def test_only_existing_table_and_reserved_gap_change(self):
        self.assertEqual(len(self.new), len(self.old))
        self.assertEqual(self.new[:512], self.old[:512])
        ranges = [(eboot.NAME_TBL, 8 * (len(entries(self.old)) + 1)),
                  (eboot.NAME_STUB, len(eboot.name_stub())),
                  (identity.LOOKUP, len(identity.lookup())),
                  (eboot.NAME_INDEX, 1024)]
        ranges = sorted((eboot._off(self.segs, a), eboot._off(self.segs, a) + n)
                        for a, n in ranges)
        start = 0
        for lo, hi in ranges:
            self.assertEqual(self.new[start:lo], self.old[start:lo])
            start = hi
        self.assertEqual(self.new[start:], self.old[start:])
        self.assertLessEqual(eboot.NAME_STUB + len(eboot.name_stub()), eboot.NAME_INDEX)
        self.assertEqual(eboot.NAME_INDEX + 1024, 0x78d000)
        with patch.object(eboot, 'HOOK_HEXPROBE', (0x81, 0x40)):
            self.assertLessEqual(eboot.NAME_STUB + len(eboot.name_stub()), eboot.HEXTBL_VA)
        with self.assertRaises(SystemExit):
            indexed(self.new)  # occupied padding must not be overwritten
        damaged = bytearray(self.new)
        damaged[eboot._off(self.segs, eboot.NAME_INDEX)] ^= 1
        with self.assertRaises(AssertionError):
            eboot.check_name_index(damaged, self.segs)

    def test_hardware_two_load_layout_keeps_headers_and_permissions(self):
        import ppc_permissions
        old = Path('work/output/ps3_hardware_0.9.6/EBOOT-two-load.elf').read_bytes()
        new = indexed(old)
        self.assertEqual(len(old), len(new))
        self.assertEqual(old[:512], new[:512])
        self.assertEqual(ppc_permissions.loads(old), ppc_permissions.loads(new))
        self.assertEqual(len(ppc_permissions.loads(new)), 2)
        for raw in (b'\xff\xff', 'ヒビキ'.encode('cp932'),
                    digraph.encode_mixed('Hibiki', self.mapping)):
            self.assertEqual(self.draw(old, raw)[0], self.draw(new, raw)[0])
        native = Path('work/EBOOT_dec.elf').read_bytes()
        for blob in (self.new, new):
            result = ppc_permissions.check_changed_branches(native, blob)
            self.assertGreater(result['direct_branch_edges'], 0)


if __name__ == '__main__':
    unittest.main()
