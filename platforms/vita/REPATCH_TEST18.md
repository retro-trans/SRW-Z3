# Physical PS Vita English test18

Target: **PCSG00264, Japanese version 01.00**, with a compatible rePatch
plugin already enabled. This local development package is not a VPK or a
standalone game. Physical-Vita boot, performance and save/load are unverified.

## Install

1. Confirm your original Japanese game runs without the patch and matches
   PCSG00264 version 01.00. Do not remove updates to force compatibility.
2. Back up saves and any existing `ux0:rePatch/PCSG00264` folder to your PC.
   Close the game completely. Keep at least 500 MB free for the extracted
   patch, plus room for backups.
3. Extract `SRW-Z3-Vita-rePatch-test18-hardware-test.zip` on your PC.
   Confirm `FILES.json` says `hardware_test_candidate` and `missing_files`
   is empty. A file named `NEEDS-SELF-AUTH.zip` is incomplete: do not install it.
4. If an earlier patch is present, move its folder to your PC backup rather
   than merging patches. Through VitaShell USB or FTP, copy the extracted
   `rePatch/PCSG00264` folder into `ux0:rePatch/`.
5. Check that `eboot.bin`, `self_auth.bin`, `CommonData` and `DATA` are directly
   under `ux0:rePatch/PCSG00264`. Avoid duplicate nested folders. Copy the
   complete package together; its executable, fonts and scripts are paired.
6. Leave `ux0:app`, official update data, `sce_sys` and savedata untouched.
   Disconnect cleanly and launch your existing Japanese game's bubble.

The included `self_auth.bin` is sanitized from the existing local game dump;
padding and shared-secret fields are zeroed. Do not replace it with a raw dump
or share raw authentication/license files. No license, firmware, plugins,
emulator-only modules, saves or unchanged game files are included.

If rePatch is not already configured, confirm your firmware and plugin version
before changing configuration. This package does not install or configure it.

## Coverage and limits

Rebuilt from the current shared English catalog after PS3 0.9.0 using the
existing Vita-native adapters: story and post-save scenes, battle subtitles,
libraries, keyword text, gameplay terms and supported UI/artwork. No PS3
executable offsets or textures are copied into Vita.

The PS3-specific staff-roll and ending-teaser adapters are not ported to Vita;
those screens remain unchanged. This is not a claim of PS3 feature parity,
complete screen coverage or a finished Vita release. Dynamic UI, highlight
rectangles and text layout still need live testing. File verification does
not establish successful physical-Vita boot or firmware/plugin compatibility.

## Test and roll back

Start New Game; check the title, narration, dialogue, menus and a battle in
both animation modes. Save to a new spare slot, close the game, reload it and
test suspend/resume. Keep your main save backed up. Report screenshots/errors
with the test18 label, firmware version and rePatch version.

To disable, close the game and rename `ux0:rePatch/PCSG00264` to an unused
name such as `PCSG00264.english-disabled`. Restore your earlier backed-up patch
folder if needed. No original game files need replacing or reinstalling.
Disabling a patch does not undo saves made during testing.
