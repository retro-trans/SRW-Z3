# Jigoku-hen DLC integration — 2026-11-08

Retro Trans 0.5.22 and Z3 0.9.5 are published. The complete PS3 build, hardware
ISO and all 29 matched DLC packs pass local verification; all public assets
downloaded through GitHub API match local hashes. No installation was performed.
Normal release-download URLs currently return HTTP 504, and catalog workflow
42464714818 failed three attempts. Automatic public DLC discovery and catalog
enrollment remain unverified; do not declare release work complete yet.

Current patch-only bundle: `work/output/retro-trans-dlc-0.9.5/`
`SRW-Z3-v0.9.5-PS3-DLC-patches.zip` (2,308,098 bytes; SHA-256
`0c32761d2939ba3e6fd2ccd95fe5cf915ec08771945ab179c3ba69bb4828830a`).
All 29 deltas, subset/current-input delivery, original preservation and wrong
base refusal pass. Proof: `work/output/retro-trans-dlc-integration-0.9.5/INTEGRATION-RESULT.json`.
Includes the pending Bonus Scenario menu/notices, narration and Axio fixes
through the matching complete 0.9.5 base. PS3 DLC is not Vita DLC support.

The **PS3 DLC** tab accepts an original EDAT folder, exact English ISO/game
folder, optional local patch ZIP, and new output directory. It handles any
nonempty subset of the 29 supplied packs (0301–0324, 0327–0331). It does not
supply missing gifts or unlock DLC.

## Historical 0.9.4 local test artifacts

- `work/output/retro-trans-dlc-0.9.4-test1/` contains the patch profile,
  `SRW-Z3-v0.9.4-PS3-DLC-patches.zip` (2,308,098 bytes), proof and checksums.
- `work/output/retro-trans-dlc-integration-test1/INTEGRATION-RESULT.json`
  records all-pack, subset, already-current and wrong-base tests.

The sibling tools suite ran 343 tests successfully (4 platform-dependent skips).
After the final immutable-catalog checks, 18 DLC and 43 catalog tests passed
again. Existing app/other-platform routes remain covered by that suite.

That earlier test repackaged verified **0.9.4**, not the later source-only
bonus-menu/notices, narration-reflow or Axio fixes. Those need the next
authorized coherent game/DLC build. Do not mix this bundle with other fonts
or executable, even when version labels look identical.

## Reproduce (dry-run first)

Use the sibling Retro Trans Python environment and
`tools/build_retro_trans_dlc.py` with:

```text
--package work/output/jigoku_dlc_0.9.5_private
--snapshot work/output/ps3_hardware_0.9.5/snapshot
--iso work/output/ps3_hardware_0.9.5/SRW-Z3-English-0.9.5-hardware-test1.iso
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
