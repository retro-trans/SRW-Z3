"""All shared operation conditions, selected by proven native Lua sources.

Earlier ports expanded only mission_conditions_all (the later repair batch).
Older ui_hook/issue_hook/mission_conditions_hook entries need the same Lua
escaping, default-name, numbering and complete-line handling. No PS3 code,
addresses, name-buffer writes or partial-string matching is used here.
"""
from collections import defaultdict
import mission_conditions
from category_port import require

GROUPS = ('ui_hook', 'issue_hook', 'message_class_hook',
          'mission_conditions_hook', 'mission_conditions_all')
PREFIXES = ('', '１．', '２．', '３．')


def variants(jp):
    # This inventory includes both Lua-escaped and already-decoded CP932.
    # A decoded ソ has a trail 0x5c, not another Lua escape to strip.
    try:
        return mission_conditions.displayed_variants(jp)
    except UnicodeDecodeError:
        return {jp, jp.replace('ヒビキＡ', 'ヒビキ')}


def hooks(port):
    sources = getattr(port, 'native_mission_sources', set())
    index = defaultdict(set)
    for group in GROUPS:
        if group not in port.catalog.manifest['groups']:
            continue
        definitions = port.catalog.document('localization/messages/'+group+'.json')['messages']
        for mid, definition in definitions.items():
            jp = definition.get('source')
            if not jp or jp.encode('cp932') not in sources:
                continue
            en = port.text(port.catalog.text(mid))
            for variant in variants(jp):
                index[variant].add(en)
                if '\n' in variant:
                    require(len(variant.split('\n')) == len(en.split('\n')),
                            'Mission line alignment requires review: '+jp)
                    for j,e in zip(variant.split('\n'),en.split('\n')):
                        if len(j.strip('　 ')) >= 6 and e.strip():
                            index[j.strip('　 ')].add(e.strip())
    result = {}
    messages = set()
    missing = []
    line_keys = set()
    def add(jp, en):
        require(jp not in result or result[jp] == en,
                'Conflicting complete mission/line translation: '+jp)
        result[jp] = en
    for raw in sorted(sources):
        jp = raw.decode('cp932').replace('\\n', '\n')
        displayed = variants(jp)
        # Synthetic numbered variants are generated only from the native
        # unnumbered body; never number an already-numbered catalog entry.
        choices = set().union(*(index[v] for v in displayed))
        require(len(choices) <= 1, 'Conflicting shared mission: '+jp)
        if not choices:
            missing.append(jp)
            continue
        en = next(iter(choices))
        messages.add(jp)
        require(len(jp.split('\n')) == len(en.split('\n')),
                'Mission line alignment requires review: '+jp)
        for variant in displayed:
            for number, prefix in enumerate(PREFIXES):
                source = prefix + variant
                english = (str(number)+'. ' if number else '') + en
                add(source, english)
                if '\n' in source:
                    for j, e in zip(source.split('\n'), english.split('\n')):
                        j, e = j.strip('　 '), e.strip()
                        if len(j) >= 6 and e:
                            add(j, e)
                            line_keys.add(j)
    require(not missing, 'Untranslated native mission bodies: '+repr(sorted(set(missing))))
    return result, dict(native_messages=len(messages), keys=len(result),
                        line_keys=len(line_keys), complete=True)
