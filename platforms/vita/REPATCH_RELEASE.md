# Physical Vita English release candidate

Target: Japanese PCSG00264 version 01.00, with a compatible rePatch plugin.
This overlay is not a standalone game, VPK, or Vita3K installation package.
File and patch checks do not establish physical-console boot or gameplay.

## Create and install the overlay

Use Retro Trans 0.5.16 or later and its hardware rePatch workflow. Select your
original Japanese PKG and its own matching local work.bin/.rif, then choose a
new output folder. Select the release's Vita rePatch patch ZIP as the local
patch, or leave it blank for game-matched online discovery after publication.
Never upload or share your license. The original package and license remain
unchanged; conversion is isolated from your existing emulator installation.

Close the game and back up saves and any existing ux0:rePatch/PCSG00264 folder.
Move the old overlay into your backup rather than merging versions. Copy the
complete generated rePatch/PCSG00264 folder to ux0:rePatch/PCSG00264 using
VitaShell. Keep eboot.bin, self_auth.bin, CommonData and DATA together directly
inside that folder. Do not overwrite ux0:app, official updates, or savedata.
The executable permissions are sanitized; no raw dump or license is bundled.

For a private development hardware ZIP, verify FILES.json reports
hardware_test_candidate with an empty missing_files list before copying the
same rePatch folder. Never distribute that full-data development ZIP.

## Test and disable

Check New Game, narration, dialogue, menus, both battle-animation modes,
keyword highlights, staff-roll scrolling and ending-teaser animations. Save
to a spare slot, close the game and test reload and suspend/resume. Report the
release number, firmware and rePatch version with screenshots. These checks
remain outstanding until performed on the exact build.

To disable the patch, close the game and move the overlay to your PC backup.
Restore a previous complete overlay if needed. Leave the installed game and
saves alone; disabling a patch does not undo saves made during testing.
