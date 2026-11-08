"""PS3 DLC-only narration markers and native mission/team draw keys.

Never rewrite team names in Lua: they can be gameplay identifiers. Narration
uses unique short keys in the original text spans; all timing/position bytes
remain intact. English is held by the existing bounded executable draw table.
"""
import hashlib
import re
from functools import lru_cache

import localization
import terms
import mission_conditions
import jigoku_dlc_labels as labels
import jigoku_dlc_narration as narration


@lru_cache(maxsize=1)
def prose_only_keys():
    """Keep prose glossary expansion separate from native UI name hooks.

The DLC aliases did not exist in the shipped generic draw table. Retain
every one found in native RPW/library name fields; direct ELF-resident names
and explicit UI hook keys are handled separately by name_hook as before.
No prior-release name key is removed.
"""
    from pathlib import Path
    from cpk import CPK
    import rpw
    import zukan
    import build_library
    cat = localization.Catalog()
    doc = cat.document('platforms/ps3/dlc_prose_aliases.json')
    candidates = {cat.definition(mid)['source'] for mid in doc['message_ids']}
    k = CPK('work/lib/RPW_DATA.CPK')
    native = set(rpw.jstrings(k.read(k.files[0])))
    for path in Path('work/lib').glob('MTZKN_*.CPK'):
        k = CPK(str(path))
        for f in k.files:
            _, fields = zukan.parse_ordered(k.read(f))
            native.update(raw.rstrip(b'\0').decode('cp932').strip('「」')
                          for tag, raw in fields if tag in build_library.NAME_FIELDS)
    return candidates - native


def put(result, key, value):
    if key in result and result[key] != value:
        raise ValueError('Conflicting DLC draw key: ' + key)
    result[key] = value


@lru_cache(maxsize=1)
def narration_rows():
    cat = localization.Catalog()
    index = terms.index(cat.legacy('analysis/glossary.json'))
    definitions = cat.document('localization/messages/jigoku_dlc_narration.json')['messages']
    rows = []
    for number, (mid, definition) in enumerate(sorted(definitions.items())):
        # Eight native bytes, less than even the shortest ten-byte source.
        key = ('D%03X' % number).translate(str.maketrans(
            'D0123456789ABCEF', 'Ｄ０１２３４５６７８９ＡＢＣＥＦ'))
        raw = definition['source'].encode('cp932')
        if len(key.encode('cp932')) > len(raw):
            raise ValueError('DLC narration marker exceeds native string')
        rows.append((mid, definition, key, terms.expand(cat.text(mid), index)))
    if len(rows) != 109 or len({r[2] for r in rows}) != 109:
        raise ValueError('Unexpected DLC narration coverage')
    return rows


@lru_cache(maxsize=1)
def hooks():
    cat = localization.Catalog()
    index = terms.index(cat.legacy('analysis/glossary.json'))
    definitions = cat.document('localization/messages/jigoku_dlc_labels.json')['messages']
    result = {}
    for mid, definition in definitions.items():
        jp, en = definition['source'], terms.expand(cat.text(mid), index)
        category = definition['context']['category']
        if category == 'operation_condition':
            variants = mission_conditions.expand([dict(jp=jp, en=en, role='sr')])
        else:
            variants = [dict(jp=value, en=en) for value in mission_conditions.displayed_variants(jp)]
        for row in variants:
            put(result, row['jp'], row['en'])
            if category == 'operation_condition':
                for source, english in zip(row['jp'].split('\n'), row['en'].split('\n')):
                    put(result, source.strip('　 '), english.strip())
    for _, _, key, en in narration_rows():
        put(result, key, en)
    return result


def patch_narration(stage, raw):
    selected = [r for r in narration_rows() if r[1]['context']['stage'] == stage]
    if not selected:
        raise ValueError('Missing DLC narration binding: ' + stage)
    out = bytearray(raw)
    allowed = set()
    for mid, definition, key, _ in selected:
        context = definition['context']
        if hashlib.sha256(raw).hexdigest() != context['source_sha256']:
            raise ValueError('DLC narration hash changed: ' + mid)
        off = context['offset']
        old = definition['source'].encode('cp932') + b'\0'
        if raw[off:off + len(old)] != old:
            raise ValueError('DLC narration string changed: ' + mid)
        marker = key.encode('cp932') + b'\0'
        out[off:off + len(marker)] = marker
        allowed.update(range(off, off + len(marker)))
    assert len(out) == len(raw)
    assert all(a == b or i in allowed for i, (a, b) in enumerate(zip(raw, out)))
    return bytes(out)


def check_source():
    labels.check_catalog(localization.Catalog())
    _, problems = narration.canonical_answers(localization.Catalog())
    if problems:
        raise ValueError(problems)


def check_hooks(entries, mapping, widths):
    import eboot
    from intermission_layout import ink
    for key, en in hooks().items():
        expected = eboot._encode_marked(en, mapping)
        actual = entries.get(key.encode('cp932'))
        if actual is None or actual[1] != expected:
            raise ValueError('Missing/mismatched DLC executable hook: ' + key)
    for _, _, key, en in narration_rows():
        assert ink(en, mapping, widths, 32) <= 850, key
    cat = localization.Catalog()
    defs = cat.document('localization/messages/jigoku_dlc_labels.json')['messages']
    for d in defs.values():
        if d['context']['category'] == 'operation_condition':
            for prefix in ('', '１．', '２．', '３．'):
                for line in hooks()[prefix + d['source']].split('\n'):
                    assert ink(line, mapping, widths, 28) < 850, line
    print('PASS: DLC narration/mission/team executable keys and narration/mission widths.')
