# PS3 bonus-menu gift report — 2026-11-11

## Confirmed defects

The screenshots show native gift titles in Japanese and the fullwidth internal
keys M180/M181 in the synopsis. The seven gift titles (0325–0331) were silently
skipped because only the separate scenario-title catalog was consulted.

The original constructor at VA 0x13d1f8 uses a 256-byte summary/reward buffer.
At 0x13d3bc it copies the complete two-line synopsis and then appends a newline
and the reward. The shipped v0.9.6 name table contains both individual M18 keys,
but neither matches the complete composed string. Executing its actual PPC
draw stub with that buffer reproduces the unchanged markers. The old unit test
split the buffer in Python and therefore missed this lookup failure.

## Source changes and editorial review

Added seven source-bound UI definitions/English entries, without renumbering
any existing ID. Accuracy, editorial and proofreading passes covered all seven
labels; no dialogue or existing synopsis wording was changed.

| Message ID suffix | English |
| --- | --- |
| title_6e3f60 | Mystery Gift |
| title_6e3fd8 | Wonderful Gift |
| title_6e4010 | Secret Gift |
| title_6e4048 | Fun Gift |
| title_6e4080 | Surprise Gift |
| title_6e40b8 | Special Gift |
| title_6e40f0 | Exciting Gift |

The last label uses "Exciting" for the sense of anticipation in tokimeki;
no romance or specific gift contents are inferred. The gift synopsis retains
the existing DEM glossary token. Native title offsets are checked against
the original executable. All 31 titles must be covered and fit the 620px
title budget at size 28; existing native centering handles the seven additions.

All 25 two-line synopses retain short transport keys in the original buffer.
LF-terminated complete-summary prefix hooks expand the prose at draw time,
preserving appended reward bytes. They replace the 50 ineffective individual
line hooks; the existing drawer consumes a whole string and handles newlines
itself. A preliminary approach retaining both forms exceeded the executable
extension capacity and was discarded. The final implementation stores each
summary once and keeps the existing loader/segment allocation. The existing
4 KiB scratch area is sufficient by explicit size checks. No gameplay or
reward-table change is introduced.

## Validation and limits

- Six bonus-menu tests pass: shipped-bug reproduction, emitted PPC on all25
  composed summaries, multiple/empty rewards, all31 titles,
  unrelated-string fallback, live centering, source guards and width checks.
- English catalog check: zero issues. Sync preview/write changes zero legacy
  views; all596 compatibility views pass.
- Three existing centering tests pass, including180 emitted-PPC register/width
  cases. Both suffix-storage tests also pass.
- Complete executable patch preflight in memory, using the frozen0.9.6 atlas
  and normal glossary/library/weapon inputs, passes all built-in checks:
  6,919 hook entries, zero undrawable entries, extension end9,371,641 versus
  limit9,371,648 (7 bytes remain). No executable was saved. This tight margin
  must be rechecked with the eventual build's atlas and any further changes;
  do not enlarge hardware segments or bypass allocation guards.
- No game build, install or publication. Existing0.9.6 downloads are unchanged.
  A new base-game build and exact-screen runtime testing are still needed.
  Screenshots establish the gift-menu issue; the tester has not yet checked
  whether regular mission synopses display the same markers.
