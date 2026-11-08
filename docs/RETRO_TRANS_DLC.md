# Jigoku-hen DLC integration — 2026-11-08

Implemented locally in `E:/Projects/retro-trans-tools`. No release, push,
catalog publication, installation or complete game rebuild occurred.

The **PS3 DLC** tab accepts an original EDAT folder, exact English ISO/game
folder, optional local patch ZIP, and new output directory. It handles any
nonempty subset of the 29 supplied packs (0301–0324, 0327–0331). It does not
supply missing gifts or unlock DLC.

## Local test artifacts

- `work/output/retro-trans-dlc-0.9.4-test1/` contains the patch profile,
  `SRW-Z3-v0.9.4-PS3-DLC-patches.zip` (2,308,098 bytes), proof and checksums.
- `work/output/retro-trans-dlc-integration-test1/INTEGRATION-RESULT.json`
  records all-pack, subset, already-current and wrong-base tests.

The sibling tools suite ran 343 tests successfully (4 platform-dependent skips).
After the final immutable-catalog checks, 18 DLC and 43 catalog tests passed
again. Existing app/other-platform routes remain covered by that suite.

This repackages the existing verified **0.9.4**, not the later source-only
bonus-menu/notices, narration-reflow or Axio fixes. Those need the next
authorized coherent game/DLC build. Do not mix this bundle with other fonts
or executable, even when version labels look identical.

## Reproduce (dry-run first)

Use the sibling Retro Trans Python environment and
`tools/build_retro_trans_dlc.py` with:

```text
--package work/jigoku_dlc_0.9.4_20261106
--snapshot work/ps3_hardware_0.9.4_dlc_20261106/snapshot
--iso work/ps3_hardware_0.9.4_dlc_20261106/SRW-Z3-English-0.9.4-hardware-test1.iso
--out work/output/<new-patch-folder>
```

Default is dry-run: checks original/target EDAT hashes, content/license headers,
base/DLC provenance and hardware-audit ISO/executable/font identities. Add
`--write` after reviewing. Every delta is fully decoded and compared to its
intended target. No license folder is visited.

`tools/test_retro_trans_dlc_delivery.py --bundle <zip> --base <snapshot-or-game>
--out work/output/<new-test-folder>` is also dry-run first. Add `--write` to
stage original copies and run all/subset/current-input/wrong-base tests.
Original files and RPCS3 remain untouched.

## Release and installation

Follow the sibling app's `docs/PS3_DLC.md`. Keep base ISO and DLC patches
separate with explicit dependencies. Include DLC profile/ZIP/proof in canonical
release checksums; retain the normal PS3 protocol assets. Complete package-ID
registration, public-download and catalog tests before release completion.

Output contains selected EDATs plus receipt/instructions. With matching English
base and original licensed DLC installed, close the game/emulator, back up
affected DLC files, and copy only EDATs to
`dev_hdd0/game/NPJB00520/USRDIR/DLC`. Preserve metadata, licenses, other DLC and
saves. Do not remove this directory when refreshing `BLJS10256_DATA`.
This first integration has no automatic installer.

Real-file delivery proves byte identity, not hardware/gameplay. Existing user
screenshots cover menu/first intro only. Hardware DLC, the remaining scenarios
and 0314's kanji puzzle still need runtime testing.
