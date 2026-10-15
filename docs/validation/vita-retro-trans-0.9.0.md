# Vita test18 optional v0.9.0 extras — Retro Trans

Historical 0.5.2 publication evidence follows. Later on October 9 the user
approved ZIP-only migration: app0.5.2 and all153 individual Vita assets were
withdrawn after0.5.4 was published and verified. ZIP/profile and PS3 identities
are unchanged. Post-removal public PKG flow verifies154 payloads; catalog
37913522760 and old PS3 cached-client checks pass. Current evidence:
[Retro Trans 0.5.4 validation](https://github.com/retro-trans/retro-trans-tools/blob/main/docs/releases/v0.5.4-validation.md).

User approved the direct PKG + matching work.bin workflow, app release, and
publication of bare Vita deltas with reviewed sanitized permission metadata.
No new game build was requested or performed. Existing test18 targets are used.

## Input and output proof

- Exact original PCSG00264 v01.00 PKG: 2,338,423,472 bytes, SHA-256
  `3a13c11c0097ea8faa864c03add89cf7fb6e9c10bce352396ce105df884ac2fd`.
- Matching user-supplied NoNpDrm work.bin used locally, never uploaded/logged.
- Official unmodified Vita3K archive SHA-256:
  `711f1ee15c1d9edcc4efdb1eb0481f94a14081e6addb346bb854af6a81188ee8`.
- All 153 decrypted source hashes match. Complete PKG -> rePatch integration
  matches 154 payload hashes including sanitized self_auth.bin; inputs unchanged,
  temporary installation removed. No real emulator setup, installed game or save
  was used by the isolated portable converter.
- Local evidence:
  `C:/Users/Binh/AppData/Local/Temp/RetroTrans-rePatch-PKG-verified-20261009/PKG-VALIDATION.json`.

## Published extras and independent download proof

- Added 153 bare `VITA-PCSG00264-test18-NNN.xdelta` files plus
  `VITA-REPATCH.json` to existing release 407510820 (v0.9.0). No extra patch ZIP.
- Profile SHA-256:
  `05160f7aed88337fc84890440a0b06e53e563e2d66ae42948bea4fd0c79bbdb0`.
- Sanitized auth has only executable authority/capability/attribute fields;
  shared-secret and padding regions are zero. This metadata was explicitly
  approved. No work.bin, raw auth dump, PKG, full game file or private source.
- All five original PS3 asset IDs/sizes/digests remain unchanged. No game tag
  rewrite. Public README-only commit a22db2ae88fff2ba2792af531b6b2f1029b05238;
  release instructions updated through the API, not a private source push.
- All 154 actual public downloads verified independently; applying the public
  deltas reproduces all 154 target hashes. Evidence in sibling tools:
  `.integration/vita-publication/public-verified.json`, plus before/after release
  inventories and public README/notes snapshots.

## Catalog and app gate

- Separate Vita profile/asset validation was added to the catalog builder.
  Unknown extras still fail, and recorded Vita profile identities cannot be
  replaced or removed. Standard PS3 manifest/assets/routes remain unchanged.
- Catalog run 37907498783 passed; commit 61aadb6 records Vita discovery metadata.
  Earlier validated run hit a normal concurrent-push conflict; rerun passed.
- Live catalog and pre-Vita/pre-0.9.0 cached refreshes pass immutable identity
  checks. Original/.21/.22/.23/.24/.25 routes reach PS3 0.9.0 unchanged. The old
  v0.5.1 parser independently accepts the live data and produces identical paths.
- 181 app tests run: 180 passed, one opt-in online skipped. CI 37907351703 passed.
  Fixed a CI short-path test-fixture issue without weakening production guards.
- Local standalone 0.5.2 startup and packaged next-launch update pass. Tagged
  release run 37907763867 passed tests/build/health/update before publication.
- App v0.5.2 published at 2026-10-09T08:55:32Z from 7a0039f. Actual public
  EXE/ZIP/UPDATE downloads pass, including ZIP/EXE equality, downloaded EXE
  health and isolated update staging for 0.5.1. Public EXE: 13,646,456 bytes,
  SHA-256 `a15e99fce8eef3012e81186444aeaa2c403183220be885c2181cba610e19594c`.

Physical boot, gameplay and save/reload of this exact integration remain
unverified. Vita staff roll and ending teaser are still Japanese. This is not
a Vita3K installer or PKG-to-PKG xdelta; that separate request remains unresolved.
