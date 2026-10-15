"""Reuse verified PS3 text on Vita, including native line-split draw paths.

No PS3 addresses, runtime format strings, partial-string matching or invented
translations. Whole native messages must be proven before registering their
aligned complete lines. Disagreeing lines are excluded, not order-selected.
"""
from collections import defaultdict
from category_port import require, encoded


def hooks(port, executable, info, regions, native, existing, blocked=()):
    import ui_text
    result = {}
    candidates = defaultdict(set)
    provenance = defaultdict(set)
    def add(key, en, mid):
        # Do not resurrect a source that the main catalog rejected because
        # different contexts require different English (e.g. Finish/End).
        if key in blocked:return
        if ui_text.has_format(en,english=True) or '$' in en or '《' in en:
            return
        if any(0xE000<=ord(c)<=0xF8FF and c not in port.mapping for c in en):
            return
        value = encoded(en,port.mapping)
        if max(map(len,value.split(b'\n'))) > 256:
            return
        candidates[key].add(value)
        provenance[key].add(mid)

    # Some older PS3 bindings carry Japanese beside the adapter rather than
    # in message definitions (the English still comes from the shared locale).
    # Reuse only text pairs, NEVER their PS3 offsets or font control prefixes.
    import key_help_labels,command_choice_labels,intermission_layout
    import training_help_layout,tag_reward_layout,command_layout,trader_ui
    extras={**key_help_labels.LABELS,**key_help_labels.EXTRA,**command_choice_labels.utf8_labels(),
            **command_layout.EXTRA_DIALOGS,
            **intermission_layout.PARTS}
    extras.update(dict(training_help_layout.ROWS.values()))
    extras.update(dict(tag_reward_layout.ACTION_ROWS.values()))
    extras.update(dict(tag_reward_layout.TACTICAL_ROWS.values()))
    extras.update({jp:en for jp,en in trader_ui.ROWS.values() if len(jp)>3 and en})
    for jp,en in extras.items():
        raw=jp.encode('cp932')
        # A settings row is split into individual, complete menu lines.
        in_widget=raw in native or any(raw in item.split(b'\n') for item in native)
        in_sjis=any(b'\0'+raw+b'\0' in r for r in regions)
        in_utf8=any(b'\0'+jp.encode('utf-8')+b'\0' in r for r in regions)
        if not (in_widget or in_sjis or in_utf8):
            continue
        if in_widget or in_sjis:add(raw,en,'shared_ps3_adapter')
        if in_utf8:
            add(jp.encode('utf-8'),en,'shared_ps3_utf8')
            add(ui_text.converted_key(jp,executable,info),en,'shared_ps3_utf8')
        if in_widget and len(jp.split('\n'))==len(en.split('\n')):
            for j,e in zip(jp.split('\n'),en.split('\n')):
                if j:add(j.encode('cp932'),e,'shared_ps3_widget_line')

    # ASSF and executable messages can be split by line before reaching the
    # draw hook. Use only aligned canonical lines; never guess reflow pairs.
    no_line_pairs={'parts_desc_hook','skill_hook','ability_hook','spirit_hook',
                   'bonus_descriptions','destroy_quotes','activation_prompts',
                   'weapon_requirement_runtime','trader_upgrade_text',
                   'mission_conditions_hook','song_deployment_labels',
                   'command_swap_labels','map_weapon_info'}
    for group in ui_text.GROUPS:
        if group in no_line_pairs:
            continue
        if group not in port.catalog.manifest['groups']:
            continue
        for mid, row in port.catalog.document('localization/messages/'+group+'.json')['messages'].items():
            if ui_text.scoped_parity(group,mid,row):continue
            jp = row.get('source')
            if not jp or '\n' not in jp or ui_text.has_format(jp):
                continue
            try:
                raw = jp.encode('cp932')
            except UnicodeError:
                continue
            utf8 = jp.encode('utf-8')
            is_native = raw in native or any(b'\0'+raw+b'\0' in r or b'\0'+utf8+b'\0' in r for r in regions)
            if not is_native:
                continue
            en = port.text(port.catalog.text(mid))
            jl,el = jp.split('\n'),en.split('\n')
            if len(jl) != len(el):
                continue
            for j,e in zip(jl,el):
                if not j.strip() or not e.strip():
                    continue
                # A complete displayed widget line is safe even when short;
                # prose fragments require the same conservative PS3 threshold.
                if raw not in native and len(j.strip('　 ')) < 6:
                    continue
                for source in {j,j.strip('　 ')}:
                    for key in (source.encode('cp932'),ui_text.converted_key(source,executable,info)):
                        add(key,e.strip(),mid)

    # The shared mission adapter already models exact Lua display escaping,
    # default protagonist variants, numbered conditions and line draw calls.
    import mission_conditions
    missions = (mission_conditions.additional_lines()
                if 'mission_conditions_all' in port.catalog.manifest['groups'] else [])
    proven=[]
    native_missions = getattr(port,'native_mission_sources',set())
    for row in missions:
        variants=mission_conditions.displayed_variants(row['jp'])
        if not any(s.encode('cp932') in native_missions for s in variants):
            continue
        proven.append(row)
    for row in mission_conditions.expand(proven):
        add(row['jp'].encode('cp932'),row['en'],'mission_conditions_all')
    for jp,en in mission_conditions.line_hooks(proven).items():
        add(jp.encode('cp932'),en,'mission_conditions_all:line')

    # Native menus concatenate these bounded literals before calling the
    # drawer. Enumerate only complete results, never hook generic fragments.
    def literal(s):
        raw=s.encode('cp932')
        return raw in native or any(b'\0'+raw+b'\0' in r for r in regions)
    composed=0
    import record_screen_labels,unlock_reports,trader_upgrade_text
    for jp,en in record_screen_labels.TARGETS.items():
        if any(jp==a+b and literal(a) and literal(b)
               for a in ('自分','味方','敵') for b in ('単体','全体','周囲','チーム')):
            add(jp.encode('cp932'),en,'shared_ps3_spirit_target');composed+=1
    if literal('『') and literal('』を達成'):
        conditions={**unlock_reports.CONDITIONS,**trader_upgrade_text.hooks()}
        for jp,en in conditions.items():
            if jp.startswith('『') and jp.endswith('』を達成') and literal(jp[1:-4]):
                add(jp.encode('cp932'),en,'shared_ps3_unlock_condition');composed+=1
    prefix,suffix=(row[2] for row in unlock_reports.PARTS)
    if literal(prefix) and literal(suffix) and 'parts' in port.catalog.manifest['groups']:
        import rpw
        archive=port.cpk('CommonData/MtData/rpw_data.cpk')
        names=set(rpw.jstrings(archive.read(archive.files[0])))
        pairs={d['source']:port.text(port.catalog.text(mid)) for mid,d in
               port.catalog.document('localization/messages/parts.json')['messages'].items()
               if d.get('source') in names}
        pairs.update({d['source']:en for _,d,en in trader_upgrade_text.rows()
                      if d['context']['role']=='name' and literal(d['source'])})
        for jp,en in pairs.items():
            full=unlock_reports.PARTS[0][3]+en+unlock_reports.PARTS[1][3]
            for middle in (jp.encode('cp932'),encoded(en,port.mapping)):
                add(prefix.encode('cp932')+middle+suffix.encode('cp932'),full,
                    'shared_ps3_unlock_notice')
            composed+=1

    conflicts=[]
    for key, values in candidates.items():
        if len(values)!=1 or (key in existing and existing[key] not in values):
            conflicts.append(sorted(provenance[key]))
            continue
        result[key]=next(iter(values))
    import ending_port
    credits,credit_audit=(ending_port.credit_hooks(port)
                         if 'ending_staff' in port.catalog.manifest['groups'] else ({},{}))
    require(all(k not in existing or existing[k]==v for k,v in credits.items()),'Staff key conflicts with UI')
    require(all(k not in result or result[k]==v for k,v in credits.items()),'Staff key conflicts with line')
    result.update(credits)
    import narration_parity
    narration,narration_audit=(narration_parity.hooks(port)
        if 'chapter_narration' in port.catalog.manifest['groups'] else ({},{}))
    require(all(k not in existing or existing[k]==v for k,v in narration.items()),'Chapter key conflicts with UI')
    require(all(k not in result or result[k]==v for k,v in narration.items()),'Chapter key conflicts with line')
    result.update(narration)
    return result,dict(staff_roll=credit_audit,mission_messages=len(proven),
                       composed_messages=composed,
                       chapter_narration=narration_audit,
                       additional_keys=len(result),excluded_line_conflicts=conflicts,
                       runtime_tested=False)
