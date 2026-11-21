# Build and release numbering

## Required update notice (2026-11-10)

Include a prominent notice in every PS3 release: after every patch update,
close the game/emulator, back up and delete only the installed game-data folder
`dev_hdd0/game/BLJS10256_DATA` before starting the updated game. It is recreated
on launch. Old installation data can override updated translations. Load an
in-game save after a fresh boot, not an emulator save state.

Never shorten this to "delete DATA": explicitly protect `PS3_GAME/USRDIR/DATA`,
Vita DATA folders, saves, DLC (`NPJB00520`), licenses and other games. This is a
PS3/RPCS3 instruction, not a Vita update step.

PS3 builds now require the [dual-target packaging workflow](../platforms/ps3/README.md#required-dual-target-packaging-2026-09-19):
use the hardware-wrapped snapshot for both console delivery and RPCS3, never
the raw-ELF intermediate. The user-confirmed hardware baseline is local .15;
this does not change previously published artifacts or authorize a release.

For future desktop-patcher distribution, also follow
[Retro Trans release preparation](RETRO_TRANS_RELEASES.md). Existing local build
and snapshot numbering below remains in effect. Standard manifest generation,
private testing and public catalog enrollment are separate steps; publication,
tags and uploads require an explicit user request.


## Public release: 0.9.7 (2026-11-21)

Published PS3-only release: https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.7.
Eight patch-only assets, original and 0.9.6 ISO routes, matching 29-pack DLC bundle.
Local full round trips, delivery cases, publication validator and uploaded hashes
pass using Retro Trans 0.5.23. All actual public downloads, live/cached routes,
anonymous Vita discovery and public DLC delivery pass. Catalog workflow
44894109620 succeeded at 0db21435305b90404b12c518f54d6c01aa447255;
see [validation](validation/0.9.7.md) and [notes](releases/0.9.7.md).
Vita remains at 0.9.6. No measured FPS or physical-gameplay claim. Private source
97b289f; public tag 6906734. No source, ISO, EDAT or license upload.

## Public release: 0.9.6 (2026-11-08)

Published15:49:07UTC, release438345287:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.6.
Vita UI/layout follow-up fixes; PS3 is strictly a0.9.5 title-footer version update.
All12 patch-only assets, ISO/component round trips, unchanged29-DLC delivery,
actual public Retro Trans0.5.22 integrations, uploaded/public hashes, anonymous
discovery and live/cached routing pass. Catalog workflow42496726405 succeeds at
3d888b3008c13aa9942cf8bcbff503829742f945; earlier assets and identities unchanged.
PS3 installed with220 matching targets, full-disc verification and44 unchanged
saves; prior files/cache retained. Source1efcd09 is private; public tag6906734
contains existing public docs only. No new app release or full-game upload.
No fresh gameplay confirmation; Hibiki's reported defeat condition remains
unresolved. See [notes](releases/0.9.6.md) and [validation](validation/0.9.6.md).

## Public release: 0.9.5 (2026-11-08) — initial enrollment delayed

Update with0.9.6: normal downloads recovered and catalog enrollment/routes
through0.9.5 now pass. The following records the original publication delay.

Published 08:51:39 UTC, release 438133077:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.5.
12 patch-only assets cover PS3 original/0.9.3 ISO routes, hardware Vita rePatch,
Vita3K PKG and optional PS3 DLC. All builds, local round trips, 29-DLC delivery,
actual public Retro Trans 0.5.22 original-PKG integrations, uploaded hashes and
actual GitHub API downloads pass. Existing releases remain unchanged.
Private PS3 source a94864f / Vita source bd7c48e remain local; public tag6906734
uses existing public docs. No full games/DLC/licenses or private source upload.

GitHub normal download URLs return HTTP504 (including old v0.9.3). Catalog
workflow42464714818 failed all three attempts without changing catalog data.
Public discovery and live/cached0.9.5 route validation are still required;
this release is published but the mandatory integration gate is NOT complete.
No emulator installation or fresh gameplay test. See [notes](releases/0.9.5.md)
and [validation](validation/0.9.5.md).

## Public release: 0.9.3 (2026-10-20)

Published15:57:19UTC, release418584027:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.3.
PS3 Pilot Info default-name display regression fixed; Vita rebuilt with
unchanged0.9.2 game bytes. Nine patch-only assets: five standard PS3 protocol
files, hardware rePatch profile/ZIP and Vita3K component profile/ZIP.
Both ISO roundtrips,155/160 Vita deltas and both original-PKG integrations
pass; native Vita3K installation verifies589 files. All uploaded/public
download hashes and anonymous Vita discovery pass. Retro Trans0.5.17,
scoped catalog workflow39453446836 and catalog9f2adfaa pass live/cached
refresh with immutable previous identities/routes and no reset.
PS3 installed into game/,220 target and560 full-disc hashes verified,
40 saves unchanged; previous files/cache backed up. Actual game sourcebdcb6fc
remains private; public tag6906734 is existing public docs. No new app
release or game/license upload. Exact-build gameplay is untested.
See [release notes](releases/0.9.3.md) and [validation](validation/0.9.3.md).

## Public release: 0.9.2 (2026-10-15)

Published05:49:33UTC, release413457514:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.2.
PS3 and Vita share the current English source. Exactly seven patch-only assets;
PS3 original/.9.0 ISO routes and Vita generic rePatch ZIP/profile. Both ISO
roundtrips,155Vita delta roundtrips, original-PKG app integration, uploaded and
actual public downloads, and Vita Automatic discovery pass. Retro Trans0.5.16
or later is required for this Vita package. No new app release was created.
Catalog run38688992030 succeeded atf4e29d96; live/cached refresh and all prior
identities/routes preserved. Wrapped PS3 snapshot installed:220targets,
560folder-audit entries,40unchanged saves. Backups retained; no old cache existed.
Private build-source checkpoints2ce0ffe/03ca540 remain private; public tag
6906734 points to existing public docs. No full game, license or source upload.
Physical-console and exact-build gameplay remain unverified. See
[release notes](releases/0.9.2.md) and [validation](validation/0.9.2.md).

## Public release: 0.9.0 (2026-10-09)

Published latest 2026-10-09T04:32:58Z, release 407510820:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.9.0.
Complete staff roll, ending teaser, accumulated PS3 corrections and GethN7
Playtesting credit. Actual source 44a825938 remains private/local; public tag
730e3f4 contains only the requested README credit atop the previous public
snapshot. Do not push private source or interpret automatic source archives
as the actual build source. No visibility changes or game files uploaded.
Strict build, 51 focused tests, wrapped packaging/all 554 disc files and both
complete ISO patch round trips pass. Exactly five protocol assets, including
original/.25 patches, pass uploaded and actual public-download verification.
Retro Trans 0.5.1 at f0e937e9; catalog workflow 37884401824 succeeded at
e541685e5a58e571b23bbbb8a3c200f1a76c7d92. Live discovery and previous/older
cached refresh preserve immutable identities and original/.25/.24/.23/.22/.21
routes, without a cache reset. Wrapped snapshot installed in game/, 220 hashes
and full disc audit verified; all 32 saves unchanged, prior files/cache retained.
Exact-build gameplay, credit scrolling and physical-console tests remain
unverified. No Vita/Vietnamese release. See [release notes](releases/0.9.0.md)
and [validation](validation/0.9.0.md).

## Public release: 0.6.25 (2026-10-03)

Published latest2026-10-03T16:37:57Z, release402597044:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.25.
Includes pending pilot-name, banner/Ace, ECOAS and dialogue corrections.
Source601fba9, tagb76fe08 adds release records. Strict build,41focused tests,
full packaging and all554disc files pass; historical-suite limitations are
documented, not claimed all-green. Wrapped snapshot installed in game/,
220hashes/full-disc audit verified and32saves unchanged, old files/cache retained.
Exactly five standard assets: original/.24ISO patches plus verification files.
Both full round trips, uploaded hashes and actual public downloads passed
Retro Trans0.3.1 at11cd60e7. Catalog run37137618661 succeeded, commit017f5882;
the app's live URL and previous/older cached refresh preserve identities and
original/.24/.23/.22/.21 routes. No prior asset or visibility changes; no game
file upload. Exact-build gameplay/physical-console testing remains unverified.
See docs/releases/0.6.25.md and docs/validation/0.6.25.md.

## Public release: 0.6.24 (2026-09-30)

Published latest2026-09-30T01:55:53Z, release399655691:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.24.
Reuses the verified local ISO with the accumulated translation/UI corrections;
source afad7b70, tagf3865ac adds preparation notes. Exactly five protocol assets:
original/.23 ISO patches and three verification files. Both local round trips,
uploaded digests and public downloads passed Retro Trans0.3.1 at fd35841c.
Catalog run36657500064 succeeded, commit76c1f652; live and older cached-client
refresh pass immutable identities and original/.23/.22/.21 upgrade routes.
No previous assets were changed, no cache reset required, and no game files
uploaded. Local installation remains blocked by RPCS3 being open; no new
gameplay or hardware confirmation. See docs/releases/0.6.24.md and
docs/validation/0.6.24.md.

## Public release: 0.6.23 (2026-09-29 local)

Published latest2026-09-28T18:48:00Z, release398528967:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.23.
Combat-crash code placement corrected; the exact locally built/installed ISO
is reused, without rebuilding. Source a4be7ac, tag73902e3 adds release records.
Five assets: original/.22 ISO patches and three standard verification files.
Both local round trips, uploaded digests and actual public downloads passed
Retro Trans0.3.1. Catalog workflow36467800044 succeeded, commitcaa702b0;
live/cached catalog refresh routes original/.22 directly and.21 via.22 to.23,
preserving immutable identities. Earlier assets unchanged. Combat runtime
confirmation and physical-console testing remain pending; see
docs/releases/0.6.23.md and docs/validation/0.6.23.md.

## Public release: 0.6.22 (2026-09-28)

**Superseded by0.6.23:** a combat-startup crash was subsequently reproduced
and traced to injected battle-name instructions in non-executable data memory.
Its release checks below missed that condition;0.6.23 corrects placement and
adds permission-aware regression checks. Existing.22 assets remain immutable.

Published latest at2026-09-28T13:47:10Z, release398292582:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.22.
The explicitly requested release uses the existing public destination without
changing visibility. Exactly five assets: original/.21 whole-ISO patches plus
BUILD-MANIFEST.json, SHA256SUMS.txt and VALIDATION.json. Both local round trips,
uploaded digests and actual public downloads passed Retro Trans0.3.1 checks.
Catalog workflow36431167008 succeeded, commitdf0541dc; previous cached-catalog
refresh preserves immutable identities and selects both direct .22 routes.
Existing .21 assets are unchanged. Build source b1ee149, tag57a56ad includes
records/test maintenance. Wrapped snapshot installed,220 hashes verified,
26 saves unchanged. Local snapshot and per-file patches retained. No Vita/VI
game package or full-game upload. Preserved layout remains a PS3 hardware
candidate, and this exact build needs runtime confirmation. See release notes
docs/releases/0.6.22.md and checks/limitations docs/validation/0.6.22.md.

## Public reissue: 0.6.21 (2026-09-26)

**Current download policy:** at the user's later request, the .19->.21 upgrade
is withdrawn. The release retains four assets: the unchanged from-original
xdelta and its three updated metadata files. The catalog likewise exposes only
the original route. Earlier two-route publication checks below are historical.
Existing clients with that two-route catalog cached must reset it to accept
this authorized withdrawal; no runtime validation rules were changed.

Reissued at 2026-09-26T09:44:12Z in a fresh public retro-trans/SRW-Z3 repository,
release ID 397176829. All five uploaded assets match the original validated
0.6.21 bytes, sizes and SHA-256 digests. No new build or installation.
The new tag points to clean source snapshot 77cb479, not the historical build
source; BUILD-MANIFEST.json retains the actual original source commit.
Later source fixes and Vietnamese translations are not in the patch.
Public asset downloads and both routes passed Retro Trans 0.3.0 validation.
The live central catalog includes .21 via commit0208c41a. The general workflow
run36233677979 failed on unrelated SRW-Z v0.9.85 manifest naming; the Z3-only
addition retained all ten prior records and passed immutable-identity checks.
That separate global-refresh issue must be resolved for future scheduled updates.
The former repository remains private and archived under
retro-trans/SRW-Z3-private-archive-20260926; old releases/tags were backed up
locally and withdrawn. The historical publication records below are not
statements of the fresh repository's visibility or available old downloads.

## Historical private publication: 0.6.21 (2026-09-25)

Published latest at 2026-09-25T16:50:04Z:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.21.
Repository remains PRIVATE. Five verified assets: full original-to-.21 ISO
xdelta (154,763,400 bytes), exact-.19-to-.21 update (21,234,653 bytes),
BUILD-MANIFEST.json, SHA256SUMS.txt and VALIDATION.json. Both routes round-trip
to SHA256 b67c0a23924e79ab31d28c9b726535473087eee9bf8e5dd4758ce4c6ec64c3e0
(5,011,013,632 bytes). All uploaded sizes/hashes checked before publication.
Source commit 418c709ad973f02c1dd4fe641cdcec3e9aee9e3b; tag points to descendant
9464ca41692cffa84acfc7e36c617c971752e532, adding release records only.
The wrapped snapshot is installed locally with 22 saves unchanged. Runtime
testing remains pending; preserved layout is a hardware candidate, not confirmed.
See docs/releases/0.6.21.md, releases/0.6.21.json and HANDOFF.md.

## Historical publication: 0.6.13 (2026-09-14)

Published as latest at2026-09-14T13:16:06Z:
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.13.
The repository is PRIVATE (verified via GitHub); published means non-draft,
not publicly accessible. At user request, only two uploaded assets remain:
149,070,914-byte full ISO xdelta and14,825,869-byte from-0.6.3 ISO xdelta.
Per-file ZIP and its checksum were removed from GitHub; local copies retained.
Both ISO patches decode to the same4,996,823,040-byte image; all186 files match
in both directory trees. No full ISO/game/Vita upload, source commit/push or
local install. ISO assets were not changed by the ZIP removal.
Tag uses published source tip69e053705b81304657d528e9b5ee571ddb8ba9bd;
notes explicitly distinguish automatic source archives from local build work.
RPCS3 target; separate CFW hardware test remains unverified. Translation partial.
See docs/releases/0.6.13-github.md and releases/0.6.13.json.

Starting after 0.6.0, every successful complete build increments the final
number: **0.6.1, 0.6.2, 0.6.3**, including local builds not yet published.
Failed builds do not consume a number. Do not reset the counter or reuse a
number for different output.

When the user explicitly chooses a higher numeric version, pass `--version`
to the complete VWF/executable build (for example `--version 0.9.0`). The
override must exceed every issued build and release; the builder checks it
again under the numbering lock after validation. Dry-run does not reserve it.
Default builds still increment the last successful version's final number.

`tools/build_project.py` assigns the number only after the complete build,
regression checks and file hashing succeed. It records the version in
`build_manifest.json` and advances the tracked `build_version.json` counter.
Its counter also considers existing release manifests, using numeric version
ordering. Concurrent numbering is protected by `build_version.lock`; a lock
left by a terminated process needs manual inspection before removal.

The title-screen footer displays this number automatically (see
TITLE_FOOTER.md). The builder renders the prospective number, then checks
it under the numbering lock. A concurrent build claiming that number causes
a failure, never a build labeled with the wrong version. Both `version` and
`title_footer_version` in the successful manifest must match the artwork.

Run the complete VWF build described in TRANSLATING.md, using a new output
directory. Partial/debug builds without the complete validation step are not
release builds and do not receive a version.

A complete package may still be a partial translation. For an explicitly
requested release of all currently available work, append
`--partial-translation` to the complete build command. This preserves the
source audit, validates every present mission translation and all non-mission
UI, but records untranslated mission variants in `message_coverage.json`
instead of claiming full coverage. Its hash and missing count are included
in the validated build manifest. Without this option the audit remains
strict. State story-script progress separately in release notes.

Snapshot that build with:

```powershell
python tools/release.py --build work/out_0.6.1
```

The version is taken from the validated build manifest. An explicitly supplied
version must match it. The snapshotter checks every validated file's size and
SHA-256 before copying; missing, changed or unnumbered builds are rejected.
The immutable snapshot contains game files locally; only its hash manifest
may be committed. Snapshotting/publishing does not increment again.

Generate per-file patches with `tools/release_patch.py` and whole-ISO plus
previous-version update patches with `tools/iso_patch.py --prev 0.6.0`.
Provide `--iso` with the player's own pristine Japanese ISO. Decode every
distribution patch and verify its output before uploading. Publish only
xdelta patches, the application helper and documentation, never game files
or either ISO. Update installation hashes and release notes from the actual
verified output. Publishing is separate from installing into RPCS3.

## 0.6.1 preparation status (2026-09-10)

Published as the latest release at
https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.1 on 2026-09-10.
Uploaded sizes and SHA-256 digests match all three verified local packages.

Build `work/out_0.6.1` passed the full regression suite and is snapshotted as
`releases/0.6.1`: 133 game files, hash manifest `releases/0.6.1.json`.
All distribution packages are verified. The counter is 0.6.1; next build 0.6.2.
133 original-file and 132 previous-file deltas decoded to matching files.
Both ISO deltas decoded to the same image; all ZIP entries passed CRC and
content-hash checks. SHA-256 download hashes are in RELEASE_0.6.1.md.

- Integration preflight recognizes dialogue-only intermission archives.
  All **504 message variants across 58 archives** are now translated,
  including the 233 missing variants plus displayed point-label variants.
  84 victory, 116 defeat and 78 SR entries pass source-role checks.
- Serpent and Kshatriya victory hooks now say "Shoot down ...", including all
  three numbered variants. These corrections are in the verified build.
- Original ISO verified at
  `E:/SRWZ3/iso/Dai-3-Ji Super Robot Taisen Z - Jigoku-hen (Japan).iso`.
  Size: 4,431,872,000 bytes; MD5: `2cfedd95e5bdde49550cffa21c3c29a3`.
  Pass this path explicitly with `--iso` to both packaging tools; do not use
  the English ISO in that folder as the pristine source.
- GitHub authentication is confirmed as binhlt0402 with repository write
  access. On this host the CLI needs execution outside the restricted
  environment to access Windows credentials; the restricted calls falsely
  reported invalid authentication. No credentials were changed by the agent.
- No installed game, emulator state or save data was modified.

## Local build 0.6.2 (2026-09-10)

`work/out_0.6.2` is validated but not snapshotted, published or deployed.
It adds the version and GitHub address to the press-any-button title screen.
All 27 unit tests and the complete regression gate passed; all 136 output
hashes were independently checked. Only EFF member 296 changed among the
334 animation members. The other game data and all 58 plaintext stage
archives match 0.6.1; encryption regenerates the SDAT wrapper bytes.
The counter is now 0.6.2 and the next successful build will be 0.6.3.

## Local combined build 0.6.3 (2026-09-12)

`work/build_0.6.3_all` passed the complete build gate and was snapshotted to
`releases/0.6.3` (186 game files). All 132 regression tests passed. The new
Library credits were also independently verified against its font mapping.
This is an explicitly partial translation: 83/116 story scripts, 26/26
intermissions, and a separate 1034-variant mission-text backlog. The counter
is 0.6.3; the next successful build is 0.6.4. Subsequently installed for user
testing on 2026-09-12 (186 hashes verified, 16 save files unchanged); not
published. Prior game/cache backup: work/install_backups/0.6.3_20260912_182937.
Details: `RELEASE_0.6.3.md`.

On the subsequent user release request, public-facing notes were prepared at
`docs/RELEASE_0.6.3.md`, with ISO deltas and a folder-patch ZIP under
`releases/0.6.3_xdelta`. `tools/package_release.py 0.6.3` previews the patch-only
ZIP; repeat with `--write` to create/verify it (refuses overwrite). Upload
was initially blocked by approval review; the user explicitly approved the
three patch assets and GitHub destination. Published as latest on 2026-09-12
at 13:36:57 UTC: https://github.com/retro-trans/SRW-Z3/releases/tag/v0.6.3.
All three remote sizes/SHA-256 digests and release notes were verified before
publication; public status/assets were rechecked afterward. No game files
were uploaded and no local source commit/push was performed.

The user's standing preference is to install successful builds for testing.
Use `tools/install_build.ps1 -Build <validated-directory>` for preflight,
then repeat with `-Write` and filesystem approval as required. RPCS3 must be
closed. This preserves prior files/cache, verifies destination hashes, and
checks saves are unchanged. Do not force-quit gameplay or deploy mixed files.
