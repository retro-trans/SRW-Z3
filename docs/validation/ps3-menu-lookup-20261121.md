# PS3 menu lookup performance — 2026-11-21

The tester reports fluctuating Pilot List FPS on RPCS3, with 60 FPS on the
English Intermission main screen and the Japanese Pilot List. Patch version,
RPCS3 version, hardware, save and settings are not yet supplied. This source
investigation uses the immutable public 0.9.6 executable as its baseline.
It establishes avoidable work in our patch, not a confirmed runtime cause.

## Finding and change

The draw hook at `0x140F4` and name-width exact lookup at `0x1C6968` each
walked the whole translation table on a miss. The release has 6,937 entries.
English is encoded using CP932 atlas cells, so it does not benefit from the
draw hook's ASCII early return. Repeated names and numbers can therefore
pay for thousands of rejected entries on every draw or measurement.

`tools/eboot.py` now stably groups the same eight-byte table entries by their
key's first byte, and emits 256 bucket pointers. Both emitted PPC lookups
start at the relevant bucket and stop on a different byte or the sentinel.
The general drawer also avoids comparing the already matched first byte again.

Different first bytes could never match in the previous general lookup, so
preserving the order within each bucket preserves first-match behavior for
exact, prefix and joined entries, including conflicting keys. The width
helper still accepts only exact entries and preserves its original comparison
and fallback behavior. No mutable pointer cache was introduced: reused text
buffers and joined-heading state continue to be handled by the original rules.

## Boundaries

- Immutable index: `0x78CC00` through `0x78CFFF`, exactly 1,024 bytes. The
  following runtime-name helper begins at `0x78D000`. Index generation rejects
  occupied/unmapped storage or an oversized table.
- General hook: 520 bytes at `0x78C900`, checked against the index boundary.
- Width helper: 120 bytes at `0x1C6968`, within its existing 136-byte slot.
- Optional disabled-by-default hex probe digits moved to `0x78CBD0`, with
  separate code/data overlap bounds. This debug path is not enabled in builds.
- Same table size, flags, key/output pointers, strings, stack frame and scratch
  buffers. No new allocation, extension growth, ELF-header or LOAD changes.
- Tests apply only these changes to in-memory copies of both the released raw
  ELF and its hardware two-LOAD ELF. File lengths and headers remain identical;
  the existing executable-permission/branch audit passes on both layouts.
- These checks support the existing real-hardware memory boundaries. They do
  not replace a physical-PS3 test or verification of the next complete build.

## Deterministic lookup measurements

Actual emitted PPC is executed by the existing instruction harness. Counts
below are instructions in the lookup path, not elapsed time or FPS. The
fixtures are representative names/numbers, not a captured frame trace.

| Input | Lookup | Released | Indexed |
| --- | --- | ---: | ---: |
| Encoded Hibiki / Kira / Alto / Kei | Draw, per string | 82,072 | 25,242 |
| Encoded 60 / 154 / 179 | Draw, per string | 92,804 | 35,395 |
| Encoded Hibiki | Width | 107,979 | 34,393 |
| Encoded 60 / 154 | Width, per string | 112,614 | 47,975 |
| ASCII English / empty / unknown `FFFF` | Width, per string | 96,099 | 10 |
| Unknown `FFFF` | Draw | 55,537 | 44 |

The encoded examples remove approximately 57–69% of lookup instructions.
Dense buckets still require linear scans; this does not make every lookup
constant-time, nor establish how much frame time these routines consume.

## Validation

- `test_ps3_name_lookup.py`: 9 tests. Checks all 6,937 entry pointers/flags and
  per-byte priority sequences, plus emitted-code comparisons for exact,
  prefix, joined and byte-split matches, suffix rejection, unknown/empty text,
  English/numeric inputs, zero-count invalid pointers, reused subject buffers,
  joined followups, conflicting match modes in both priorities, empty tables,
  last-byte buckets, register/FP/LR preservation and index corruption guards.
  Also checks both raw and hardware layouts and direct branch permissions.
- `test_ps3_link_identity.py`: 6 tests. Updated its historical in-memory
  fixture with the shared index; measured name widths, unknown fallback,
  glossary registration, birthday hooks and dialogue context still pass.
- `test_bonus_scenario_menu.py`: 6 tests covering native composed summaries,
  rewards, 31 titles and UI geometry. The composed-draw tests use the new
  production table generator and stub, exercising the pending November11 fix.
- `test_president_report_layout.py`: 3 tests, including 180 emitted-PPC
  centering/register cases.
- `test_hook_suffix_storage.py`: 2 tests, retaining odd-address suffix storage
  and byte-reader behavior with the new table generator.

Baseline hashes (SHA-256):

- `work/output/build_0.9.6_ps3/EBOOT.BIN`:
  `7862f09f395b8abfdea51289b9af5988f28d8d1e0bae5850b8970b2f43aea475`
- `work/output/ps3_hardware_0.9.6/EBOOT-two-load.elf`:
  `416a546c45e20dfaad1e08ae09e4ba3cf1e4ef268512bffc2599d3fdedfc9ea5`

## Runtime check still required

After an explicitly requested build, compare Japanese, released English and
the new English build using the same RPCS3 version, settings and save. Check
idle Pilot List, scrolling, sorting, repeated entry/exit, pilot information,
and Intermission, after initial loading has settled. Capture frame-time/FPS
behavior and CPU/GPU timing if available. Confirm names and widths as well as
performance, then repeat functional checks on physical PS3.

No complete build, game install, emulator launch, version bump or release was
performed. Vita code and published assets are unchanged.
