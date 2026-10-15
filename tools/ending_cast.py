"""Source-guarded cast and staff roll, AIDDATAPACK member 16.

These are fixed-stride inline rows, not ordinary FSSA text-pointer records.
Translate whole draw keys through the existing relocation hook; never write
long English names into the source slots or disturb scroll metadata. Cast
rows use 'character / voice actor' so Japanese padding cannot split names.
Blank records and all native scroll metadata remain untouched.
"""
import hashlib
import re

from cpk import CPK
import localization
from intermission_layout import ink

SOURCE = 'work/orig/AIDDATAPACK.CPK'
MEMBER = 16
SOURCE_HASH = '2801680034f44d3e6b05bd71c2cb1d7914a733c74eb81d64f5ba227b1a21c0a6'
ROW_COUNT = 802
STRIDE = 110
PRODUCTION_ID = 'ui.ending_teaser:production'
PRODUCTION_OFFSET = 0x6d5a68
PRODUCTION_SLOT = 88


def production_labels():
    cat = localization.english()
    return {cat.definition(PRODUCTION_ID)['source']: cat.text(PRODUCTION_ID)}


def check_production(original, built, mapping, widths):
    """Separate UTF-8 literal, outside the scrolling AIDDATAPACK rows."""
    import eboot
    import struct
    jp,en = next(iter(production_labels().items()))
    start,end = PRODUCTION_OFFSET,PRODUCTION_OFFSET+PRODUCTION_SLOT
    assert original[start:end] == jp.encode('utf-8').ljust(PRODUCTION_SLOT,b'\0')
    assert en and en.isascii() and ink(en,mapping,widths,32) <= 1000
    expected = ''.join(chr(eboot.VWF_CP_BASE+ord(c)) for c in en).encode('utf-8')
    assert len(expected) < PRODUCTION_SLOT
    assert built[start:end] == expected.ljust(PRODUCTION_SLOT,b'\0')
    assert built[start-16:start] == original[start-16:start]
    assert built[end:end+16] == original[end:end+16]
    table = eboot.unicode_table(built,eboot._segments(built))
    for c in en:
        assert struct.unpack_from('>H',built,table+2*(eboot.VWF_CP_BASE+ord(c)))[0] == mapping[c]
    print('PASS: full production credit in native UTF-8 slot; adjacent data and font mappings preserved.')


def rows(blob=None):
    if blob is None:
        cpk = CPK(SOURCE)
        blob = cpk.read(next(f for f in cpk.files if f['id'] == MEMBER))
    assert hashlib.sha256(blob).hexdigest() == SOURCE_HASH, 'Credits source changed'
    assert len(blob) == 20 + ROW_COUNT * STRIDE
    result = []
    for n in range(ROW_COUNT):
        off = 20 + n * STRIDE
        jp = blob[off:off + 80].split(b'\0')[0].decode('cp932')
        if jp.strip():
            result.append((off, jp))
    return result


def resolve(source, group, kind=None):
    cat = localization.english()
    definitions = cat.document('localization/messages/' + group + '.json')['messages']
    matches = [mid for mid, row in definitions.items()
               if row['source'].replace('\\u3000', '\u3000').replace('\u3000', '')
               == source.replace('\u3000', '')
               and (kind is None or row['context'].get('kind') == kind)]
    assert len(matches) == 1, (source, group, kind, matches)
    result = cat.text(matches[0])
    assert result and result.isascii() and '\n' not in result, matches[0]
    return result


def cast_text(n, jp):
    """Existing shared names, not independently editable credit copies."""
    if not 3 <= n <= 250 or n in (67, 68, 243):
        return None
    if jp.startswith('「') and jp.endswith('」'):
        title = resolve(jp[1:-1], 'glossary', 'series')
        # Credit-only article omission; keep the shared full title unchanged.
        if title == 'Gurren Lagann the Movie: The Lights in the Sky Are Stars':
            title = 'Gurren Lagann Movie: The Lights in the Sky Are Stars'
        return title
    fields = re.split('\u3000{2,}', jp.strip('\u3000'))
    assert len(fields) == 2, jp
    # Source spelling variants, verified against the cast/character identity.
    aliases = {'ミレーヌ・フレア・ジーナス': 'ミレーヌ・Ｆ・ジーナス',
               'クレア・ドロセア': 'クレア・ドロセラ'}
    return (resolve(aliases.get(fields[0], fields[0]), 'glossary', 'pilot')
            + ' / ' + resolve(fields[1], 'library_voice_actors'))


def hooks():
    result = {}
    first = {}
    for off, jp in rows():
        n = (off - 20) // STRIDE
        en = cast_text(n, jp)
        if en is None:
            mid = first.setdefault(jp, 'ending_staff:r_%04d' % n)
            definition = localization.english().definition(mid)
            assert definition['source'] == jp, mid
            en = localization.message(mid)
        assert en and en.isascii() and '\n' not in en, (n, en)
        assert jp not in result or result[jp] == en, jp
        result[jp] = en
    return result


def source_keys():
    """Retain the game's CP932 bytes, including duplicate IBM/NEC mappings.

    Decoding and re-encoding is not byte-preserving for 髙 and 德. Exact
    draw-time matching must use the original bytes, not Python's preferred
    encoding of the same Unicode character.
    """
    cpk = CPK(SOURCE)
    blob = cpk.read(next(f for f in cpk.files if f['id'] == MEMBER))
    result = {}
    for off, jp in rows(blob):
        raw = blob[off:off + 80].split(b'\0')[0]
        assert jp not in result or result[jp] == raw, jp
        result[jp] = raw
    return result


def check_hooks(entries, mapping, widths):
    import eboot
    keys = source_keys()
    for jp, en in hooks().items():
        # Conservative 40px font across the full-screen credit safe area.
        assert ink(en, mapping, widths, 40) <= 1100, en
        assert entries[keys[jp]] == (0, eboot._encode_marked(en, mapping)), jp
    print('PASS: %d credit rows; original-byte hooks (including CP932 aliases) and measured widths.' % len(rows()))
