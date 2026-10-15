# Vita English test18 — xdelta patches for Vita3K and physical Vita

These downloads contain per-file xdelta patches and preparation tools, not a
game or directly installable ZIP/VPK. The combined download has two folders:
`Vita3K` and `PhysicalVita`. Choose one, or use both with separate output folders.

## Required inputs

- Your own original **PFS-decrypted PCSG00264 v01.00** game folder, directly
  containing `eboot.bin`, `DATA`, `CommonData`, `sce_module` and `sce_sys`.
  Original executable bytes must match the manifest. A retail PKG, encrypted
  PFS folder, already translated game or independently rewritten SELF will not
  match. These tools do not decrypt games or handle licenses.
- Python 3.8+ and xdelta3 on your PC (not bundled).
- For physical Vita only: your own matching base-game `self_auth.bin`, and an
  original working PCSG00264 v01.00 installation with compatible rePatch.
  Keep raw authentication/license files private. No auth file is in this download.
- At least 6 GB free on your PC for Vita3K output, or 1 GB for hardware output,
  plus backups. Each output must be new and separate from the source/package.

## Vita3K

Extract the patch download. Open a terminal in its `Vita3K` folder (or the root
of the separate Vita3K patch download). Run this read-only check with your paths:

```text
python apply_vita_release.py --source "D:/MyGame/PCSG00264" --output "D:/Z3-Vita3K-test18" --xdelta "D:/Tools/xdelta3.exe" --zip
```

After it passes, repeat with `--write` added. Wait for **SUCCESS**. Back up the
old installation and saves, close the game, then use Vita3K's **File > Install
.zip, .vpk** on the generated `SRW-Z3-Vita3K-test18-install.zip`.
Do not select the small xdelta download itself as the installer.

## Physical PS Vita

Open a terminal in `PhysicalVita` (or the separate physical patch's root):

```text
python apply_vita_hardware.py --source "D:/MyGame/PCSG00264" --self-auth "D:/Private/self_auth.bin" --output "D:/Z3-Hardware-test18" --xdelta "D:/Tools/xdelta3.exe"
```

After the check passes, repeat with `--write`. Wait for **SUCCESS**. Back up
saves and your existing patch, close the game, and copy the generated
`rePatch/PCSG00264` folder to `ux0:rePatch/PCSG00264` using VitaShell.
Keep at least 500 MB free on Vita plus backup space. Do not merge old mods,
copy emulator modules, modify `ux0:app`/official updates/saves, or install the
ZIP as a VPK. Launch your existing Japanese game bubble.

The hardware tool creates 153 changed files plus sanitized authentication
data. It preserves only the authority/capability fields needed by rePatch;
padding/shared secrets are zeroed. The original auth dump is unchanged.
It does not install or configure plugins. Confirm firmware/plugin compatibility
first if rePatch is not already working. Do not remove official updates to
force the required v01.00 match.

To disable, close the game and rename `ux0:rePatch/PCSG00264` to an unused
backup name. Restore your previous patch if needed. Keep savedata backups;
disabling a patch does not undo saves made while testing.

## Verification and limits

Every source, delta and target file is checked. Original inputs are preserved.
Never disable checksums or use a failed/partial output. Retry with a new output
folder after resolving errors. Test New Game, both battle-animation modes, a
new spare save slot, reload and suspend/resume before using your main save.

Both outputs target the verified test18 content: current shared English story,
post-save scenes, battle text and existing Vita UI/art adapters. PS3 staff-roll
and ending-teaser adapters are not ported; those Vita screens remain Japanese.
Runtime installation/gameplay and physical boot/save/load remain unverified.

These are local Vita folder-patch packages, not Retro Trans Automatic whole-ISO
patches. No publication/catalog enrollment is performed. No original game
files, authentication data, licenses, firmware or saves are in the patch ZIPs.
Do not redistribute complete game installers generated from your own files.
