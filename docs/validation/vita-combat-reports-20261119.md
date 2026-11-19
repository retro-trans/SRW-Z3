# November 19 combat screenshot review

Scope: five user reports, Episode37 SR wording plus four physical-Vita photos.
Source-only changes; public0.9.6 artifacts and installed games are unchanged.

## Translation review

Accuracy, editorial review and proofreading were performed on these four
canonical entries, comparing their complete Japanese source definitions:

- `mission_conditions_all:r_2037e0397ecc64b6`: the deadline runs from the
  objective change, not the start of the mission. Three turns, named enemy,
  Maximum Break, optional Support Attack/Attack Again and the glossary token
  are retained. The original three line boundaries are maintained for exact
  per-line matching; moving timing to line2 collided with a shared source line
  and was rejected by the mission validator before acceptance.
- `parts_desc_hook:r_b7b5625d7cd4282f` and `r_36133ad73a73ef98`: these sources
  are the single-line action-help variants. English no longer introduces a
  second line below that panel. Main pilot,40SP,once per stage and DLC-only
  restriction where present remain explicit. Measured at28px:679.875px and
  821.625px respectively. Multiline inventory variants are unchanged.
- `destroy_quotes:va_6e5c18`: screenshot identifies Kamille withdrawing.
  English now restores the first-person subject in both sentences. It does
  not imply death. Other retreat translations were checked for line delivery
  and structural alignment, not given a new corpus-wide editorial review.

## Native Vita fixes

`platforms/vita/combat_report_fixes.py` validates the original ASSF hash and
each selected native widget before editing. Both weapon-warning layers use
short unique aliases in existing slots; shared catalog wording supplies the
complete sentence and colored keyword. The English prefix is measured to
position the accent. Original palette/style remains intact.

Sub Order records A7334,A77B4,A7814,A7874,A78D4 were inventoried from the native
Vita resource. Left anchoring compensates for Latin prefix width while retaining
the original full-width number gap. The reported kills gap begins at550.5px
in1280-coordinate space; its independent native digit begins at552.5px.
Number records and values are untouched. PP,EXP,funds and remaining-selection
templates get the same correction. No ASSF section or string pointer moves.

`parity_text.py` now includes aligned complete lines from native-proven retreat
messages, including short continuation utterances. Exact matching and conflict
checks remain; arbitrary substrings and unknown sentences are not translated.
Whole-message bindings are retained. The seven shared bonus gift names were
also enrolled after the existing PS3 parity test found the November11 omission.

## Validation and limitations

Focused tests: `tools/test_vita_nov19_reports.py` checks complete quote-catalog
line coverage, executes the native ARM drawer on Kamille's separate lines,
both weapon-warning layers and both one-line item-help variants; verifies five
number gaps and unchanged numeric records; checks SR timing/token/line fit.

Regression checks include `test_vita_mission_parity.py`,
`test_vita_nov08_reports.py` and `test_vita_report_batch.py`. Catalog check,
compatibility export preview/write and the596-view compatibility check are
required. Final results: all30 tests pass (6 focused,9 mission/parity,
6 November8 regressions,9 prior report regressions); catalog check reports
zero issues and all596 compatibility views pass. The parity audit checks
2,485 source-matched PS3 text keys,294 native mission messages and1,531
mission variants. The final Vita parity table contains7,541 keys.

No new executable instructions, loader changes or gameplay changes. Hook
tables and candidate executable are assembled in memory for tests. No complete
game package was built and no physical console or Vita3K gameplay was run.
Native CPU/geometry checks do not replace the eventual physical-Vita retest.
The shared text edits also affect a future PS3 build. Its previously recorded
extension budget was tight; the normal full-build capacity guards must pass
again before delivery. This session did not build a PS3 executable.
