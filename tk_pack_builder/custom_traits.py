"""User-defined personality CEOs, added to the selected mod configuration's CCD."""
import copy
import json
import math
import os
import re
import struct
from functools import lru_cache
from pathlib import Path

from .ceo_ccd import (CeoCcd, EsfNode, DedicatedArmourCcdCloneStats,
    _top_level_record_map, _single_top_level_record, _keyed_group,
    _clone_keyed_definition_group, _clone_membership_references, _create_group_id)

PREFIX = 'hby_custom_trait_'
SOURCE = '3k_main_ceo_trait_personality_loyal'
SOURCE_NODE = '3k_main_ceo_node_trait_personality_loyal_01'
SOURCE_THRESHOLD = '3k_main_ceo_threshold_trait_personality_loyal'


def resolve_trait_source(pack_paths, profile):
    from .dedicated_armour_pool import resolve_effective_ccd, inspect_pack_ccd
    required = {'190': '!!190_expanded_region.pack',
                '190-korea': '!!190expande_korea_addon.pack'}.get(profile)
    if not required:
        return resolve_effective_ccd(pack_paths)
    candidates = [Path(p) for p in pack_paths if Path(p).name.lower() == required]
    launcher = Path(os.environ.get('APPDATA', Path.home()/'AppData/Roaming'))/'The Creative Assembly/Launcher/20190104-moddata.dat'
    if launcher.is_file():
        for item in json.loads(launcher.read_text(encoding='utf-8')):
            path = Path(item.get('packfile', ''))
            if path.name.lower() == required and path.is_file():
                candidates.append(path)
    fingerprints = [fp for p in dict.fromkeys(candidates) if (fp := inspect_pack_ccd(p)) is not None]
    if not fingerprints:
        raise ValueError('선택한 모드 구성의 특성 원본 팩을 찾지 못했습니다: '+required)
    if len({fp.sha256 for fp in fingerprints}) != 1:
        raise ValueError('서로 다른 버전의 특성 원본 팩이 발견됐습니다: '+required)
    return fingerprints[0]


@lru_cache(maxsize=1)
def effect_catalog():
    return json.loads((Path(__file__).parent/'data/custom_trait_effects.json').read_text(encoding='utf-8'))


def normalize_traits(values):
    if not isinstance(values, list) or len(values) > 64:
        raise ValueError('커스텀 특성은 최대 64개까지 등록할 수 있습니다.')
    allowed = {e['id'] for e in effect_catalog()}
    result = {}
    for value in values:
        if not isinstance(value, dict):
            raise ValueError('커스텀 특성 정의는 객체여야 합니다.')
        key = str(value.get('key', ''))
        name = str(value.get('name', '')).strip()
        description = str(value.get('description', '')).strip()
        is_title = value.get('kind') == 'title'
        if not re.fullmatch(r'hby_custom_ceo_career_[a-z0-9_]{1,64}' if is_title else r'hby_custom_trait_[a-z0-9_]{1,64}', key):
            raise ValueError('커스텀 특성 식별자가 올바르지 않습니다.')
        if not name or len(name) > 80 or len(description) > 1000:
            raise ValueError('특성 이름은 1~80자, 설명은 1000자 이내로 입력하세요.')
        raw_effects = value.get('effects', [])
        if not isinstance(raw_effects, list) or not 1 <= len(raw_effects) <= 24:
            raise ValueError('특성마다 효과를 1~24개 지정하세요.')
        effects = []; seen = set()
        for e in raw_effects:
            if not isinstance(e, dict):
                raise ValueError('커스텀 특성 효과는 객체여야 합니다.')
            identity = str(e.get('effectKey', ''))+'|'+str(e.get('scopeKey', ''))
            if identity not in allowed or identity in seen:
                raise ValueError('지원하지 않거나 중복된 특성 효과·적용 범위입니다.')
            number = e.get('value')
            if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number) or not -10000 <= number <= 10000 or number == 0:
                raise ValueError('효과 수치는 0을 제외한 -10000~10000의 유한한 숫자여야 합니다.')
            effects.append({'effectKey': e['effectKey'], 'scopeKey': e['scopeKey'], 'value': number})
            seen.add(identity)
        normalized = {'key': key, 'name': name, 'description': description, 'effects': effects}
        if is_title:
            normalized['kind'] = 'title'
        if key in result and result[key] != normalized:
            raise ValueError(f'같은 커스텀 특성의 설정이 작업 간에 다릅니다: {name}')
        result[key] = normalized
    return list(result.values())


def validate_trait_assignments(recipe, traits):
    defined = {t['key'] for t in traits}
    assigned = {k for c in [*recipe.character_clones, *recipe.character_patches]
                for k in c.trait_ceo_keys if k.startswith(PREFIX)}
    assigned.update(c.title_ceo_key for c in [*recipe.character_clones, *recipe.character_patches]
                    if (c.title_ceo_key or '').startswith('hby_custom_ceo_career_'))
    if assigned - defined:
        raise ValueError('부여할 커스텀 특성의 정의가 없습니다: '+', '.join(sorted(assigned-defined)))
    return [t for t in traits if t['key'] in assigned]


def _record(group, name):
    matches = [n for root in group for n in root.walk() if n.record_name == name]
    if len(matches) != 1:
        raise ValueError(f'지원하지 않는 CEO 구조: {name}')
    return matches[0]


def _clone_permission_bits(records, source_key, target_key):
    """Permissions are compiled CEO-ID bitsets, not string memberships."""
    create = _single_top_level_record(records, 'CEO_TABLE_CREATE')
    source_id = _create_group_id(_keyed_group(create, source_key, 'permission source'))
    target_id = _create_group_id(_keyed_group(create, target_key, 'permission target'))
    if source_id == target_id:
        raise ValueError('커스텀 CEO 권한 ID가 원본과 중복됩니다.')
    for name in ('PERMISSIONS_TABLE_POPULATE', 'SCRIPTED_PERMISSIONS_TABLE_POPULATE'):
        table = _single_top_level_record(records, name)
        for node in table.walk():
            if node.marker != 0x49:
                continue
            if len(node.payload) % 8:
                raise ValueError('지원하지 않는 CEO 권한 비트 배열입니다.')
            enabled = (source_id // 8 < len(node.payload)
                       and bool(node.payload[source_id // 8] & (1 << (source_id % 8))))
            if not enabled and target_id // 8 >= len(node.payload):
                continue
            payload = bytearray(node.payload)
            if enabled:
                payload.extend(bytes(max(0, (target_id // 64 + 1) * 8 - len(payload))))
                payload[target_id // 8] |= 1 << (target_id % 8)
            else:
                payload[target_id // 8] &= ~(1 << (target_id % 8))
            node.payload = bytes(payload)


def compile_traits(source_bytes, traits):
    ccd = CeoCcd.from_bytes(source_bytes)
    records = _top_level_record_map(ccd.root)
    def table(name): return _single_top_level_record(records, name)
    def group(name, key): return _keyed_group(table(name), key, name)
    supported = set()
    for node in ccd.root.walk():
        if node.record_name == 'EFFECT_INFOS_BLOCK':
            for g in node.groups:
                if len(g) == 4 and g[0].string_value and g[2].string_value:
                    supported.add((g[0].string_value, g[2].string_value))
    loc = {}
    for trait in normalize_traits(traits):
        source = '3k_main_ceo_career_historical_sun_ce' if trait.get('kind') == 'title' else SOURCE
        source_node = '3k_main_ceo_node_career_historical_sun_ce_01' if trait.get('kind') == 'title' else SOURCE_NODE
        source_threshold = '3k_main_ceo_threshold_career_historical_sun_ce' if trait.get('kind') == 'title' else SOURCE_THRESHOLD
        key = trait['key']; node_key = key+'_node'; threshold = key+'_threshold'
        for effect in trait['effects']:
            if (effect['effectKey'], effect['scopeKey']) not in supported:
                raise ValueError(f"현재 모드 구성에서 확인되지 않은 효과·범위: {effect['effectKey']} / {effect['scopeKey']}")
        mapping = {source_node: node_key, source_threshold: threshold, source: key}
        for family, source_key in [('CEO', source), ('CEO_THRESHOLD', source_threshold),
                                   ('CEO_NODE', source_node), ('EFFECTS_LIST', source_node)]:
            for suffix in ('CREATE', 'POPULATE'):
                record = table(family+'_TABLE_'+suffix)
                dest = mapping[source_key]
                existing = [g for g in record.groups if g and g[0].string_value == dest]
                if not existing:
                    _clone_keyed_definition_group(record, source_key=source_key,
                        replacements=mapping, allocate_create_id=suffix == 'CREATE')
        # Preserve limits/permissions from a real personality CEO, but do not
        # create a spawner: custom traits are granted only by explicit assignment.
        for name in ('CEO_TEMPLATE_MANAGER_TABLE_POPULATE', 'CEO_EQUIPMENT_MANAGER_TABLE_POPULATE', 'CEO_GROUP_TABLE_POPULATE'):
            _clone_membership_references(table(name), source, key, DedicatedArmourCcdCloneStats())
        _clone_permission_bits(records, source, key)
        ceo = _record(group('CEO_TABLE_POPULATE', key), 'CEO_RECORD').groups[0]
        if len(ceo) != 23 or ceo[12].string_values is None:
            raise ValueError('지원하지 않는 특성 CEO 구조입니다. 팩 생성을 중단합니다.')
        ceo[12].string_values = []  # Do not inherit Loyal's mutually exclusive traits.
        node = _record(group('CEO_NODE_TABLE_POPULATE', node_key), 'CEO_NODE_DATA_SECTION').groups[0]
        if len(node) != 6 or node[5].string_value is None:
            raise ValueError('지원하지 않는 특성 표시 노드 구조입니다.')
        node[5].string_value = ''  # No inherited personality opinions.
        effects = _record(group('EFFECTS_LIST_TABLE_POPULATE', node_key), 'EFFECT_INFOS_BLOCK')
        effects.groups = [[EsfNode(0x0f, string_value=e['effectKey']),
                           EsfNode(0x0a, payload=struct.pack('<f', e['value'])),
                           EsfNode(0x0f, string_value=e['scopeKey']),
                           EsfNode(0x0f, string_value='')] for e in trait['effects']]
        loc['ceo_nodes_title_'+node_key] = trait['name']
        loc['ceo_nodes_description_'+node_key] = trait['description']
    output = ccd.to_bytes()
    if CeoCcd.from_bytes(output).root != ccd.root:
        raise ValueError('커스텀 특성 CEO 데이터 재읽기 검증 실패')
    return output, loc
