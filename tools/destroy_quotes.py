"""Map shot-down / retreat quotes, as exact draw-time hooks.

When a unit is destroyed or forced out on the map, its pilot says a line from
one EBOOT table (VA 0x6f5980..0x6f72d0; e.g. Michel's
「ミスった…！　スカル２、撤退する！」). None of its 146 lines had a hook, so
every one drew in Japanese under an English speaker name.

The lines are referenced from 12-byte records (text VA, character/condition
key, type), often several characters to one generic line. Wording lives in
the `destroy_quotes` catalog group, keyed by EBOOT VA, with the translator's
speaker identification kept as context. Keys point at the Japanese already in
the ELF (no EXT copy) and there are no per-line pairs, exactly as for
bonus_descriptions.
"""
from pathlib import Path
import localization

GROUP = 'destroy_quotes'


def hooks():
    cat = localization.english()
    defs = cat.document('localization/messages/%s.json' % GROUP)['messages']
    return {d['source']: cat.text(mid) for mid, d in defs.items() if cat.text(mid)}


def line_hooks():
    """Per-line keys for the two-line quotes.

    With battle animation off, the quote appears in the map dialogue window,
    which draws a multi-line string one line per call, so the whole-string key
    never matched: 0.6.25 showed Alto's 「駄目か…！／スカル４、離脱する！」
    in Japanese, while one-line quotes such as Michel's were translated. Every
    English quote keeps the Japanese line count (catalog-checked), and a
    Japanese line shared by several quotes has one English line. The leading
    fullwidth indent of a continuation line is registered both kept and
    stripped, since the drawn line's exact form is not runtime-verified.
    """
    out = {}
    for jp, en in hooks().items():
        if '\n' not in jp:
            continue
        jl, el = jp.split('\n'), en.split('\n')
        assert len(jl) == len(el), jp
        for a, b in zip(jl, el):
            variants = {a: b}
            if a.startswith('　'):
                variants[a.lstrip('　')] = b.lstrip('　')
            for k, v in variants.items():
                assert out.get(k, v) == v, ('Shared quote line translated two ways', k)
                out[k] = v
    return out


def check_hooks(entries, mapping):
    import eboot
    original = Path('work/EBOOT_dec.elf').read_bytes()
    found = hooks()
    for jp, en in found.items():
        assert jp.encode('cp932') + b'\0' in original, jp
        assert entries[jp.encode('cp932')] == (0, eboot._encode_marked(en, mapping)), jp
    lines = line_hooks()
    for jp, en in lines.items():
        assert entries[jp.encode('cp932')] == (0, eboot._encode_marked(en, mapping)), jp
    print('PASS: %d shot-down quotes and %d quote lines hooked exactly.' % (len(found), len(lines)))
