import copy
import json
import struct
import unittest
from pathlib import Path
from tk_pack_builder.ceo_ccd import CeoCcd, _top_level_record_map, _group_key, _keyed_group, _create_group_id
from tk_pack_builder.custom_traits import compile_traits, normalize_traits, validate_trait_assignments
from tk_pack_builder.recipe import recipe_from_dict
from tk_pack_builder.delta_builder import _ceo_set_entries_for_characters


def sample():
    return {'key':'hby_custom_trait_test', 'name':'태왕의 충신', 'description':'시험용 특성',
            'effects':[{'effectKey':'3k_main_effect_character_attribute_authority_mod',
                        'scopeKey':'character_to_character_own','value':12}]}


class CustomTraitTest(unittest.TestCase):
    def test_title_permissions_survive_rebuild_with_dynamic_ids_and_all_effects(self):
        from tk_pack_builder.custom_traits import _record
        source = Path('tk_pack_builder/data/dedicated_armour_pools/korea-addon-dedicated-armour-032.ccd').read_bytes()
        title = json.loads(Path('work/gogukcheon-title.json').read_text(encoding='utf8'))['trait']
        # Allocate another CEO first so this never relies on the installed pack's ID.
        output, loc = compile_traits(source, [sample(), title])
        records = _top_level_record_map(CeoCcd.from_bytes(output).root)
        before = _top_level_record_map(CeoCcd.from_bytes(source).root)
        create = records['CEO_TABLE_CREATE'][0]
        sid = _create_group_id(_keyed_group(create, '3k_main_ceo_career_historical_sun_ce', 'source'))
        tid = _create_group_id(_keyed_group(create, title['key'], 'target'))
        trait_id = _create_group_id(_keyed_group(create, sample()['key'], 'trait'))
        self.assertNotEqual(tid, trait_id)
        def bit(payload, ident):
            return ident//8 < len(payload) and bool(payload[ident//8] & (1 << (ident % 8)))
        for table in ['PERMISSIONS_TABLE_POPULATE', 'SCRIPTED_PERMISSIONS_TABLE_POPULATE']:
            masks = [n.payload for n in records[table][0].walk() if n.marker == 0x49]
            old = [n.payload for n in before[table][0].walk() if n.marker == 0x49]
            self.assertEqual(len(old), len(masks))
            self.assertGreater(sum(bit(b,sid) for b in masks), 0)
            for a,b in zip(old,masks):
                self.assertEqual(bit(b,sid), bit(b,tid), table)
                restored=bytearray(b)
                for ident in [tid,trait_id]:
                    if ident//8 < len(restored): restored[ident//8] &= ~(1 << (ident % 8))
                self.assertEqual(bytes(restored[:len(a)]),a)
                self.assertFalse(any(restored[len(a):]))
        effects = _record(_keyed_group(records['EFFECTS_LIST_TABLE_POPULATE'][0],title['key']+'_node','effects'),'EFFECT_INFOS_BLOCK')
        actual=[{'effectKey':g[0].string_value,'scopeKey':g[2].string_value,'value':struct.unpack('<f',g[1].payload)[0]} for g in effects.groups]
        self.assertEqual(actual,title['effects'])
        repeated, repeated_loc = compile_traits(output, [sample(), title])
        self.assertEqual(repeated,output)
        self.assertEqual(repeated_loc,loc)

    def test_custom_title_category_and_assignment(self):
        from tk_pack_builder.custom_traits import _record
        from tk_pack_builder.title_registry import validate_recipe_titles
        trait=json.loads(Path('work/gogukcheon-title.json').read_text(encoding='utf8'))['trait']
        original=json.loads(Path('work/gogukcheon-trait.json').read_text(encoding='utf8'))['trait']
        self.assertEqual(trait['effects'],original['effects'])
        self.assertEqual(len(trait['effects']),12)
        recipe=recipe_from_dict({'customTraits':[trait],'characterPatches':[{'templateKey':'test','titleCeoKey':trait['key']}]})
        validate_recipe_titles(recipe)
        self.assertEqual(validate_trait_assignments(recipe,[trait]),[trait])
        entry=_ceo_set_entries_for_characters([],recipe.character_patches)[0]
        self.assertEqual(entry['titleCeoKey'],trait['key'])
        self.assertEqual(entry['addCeos'],[])
        source=Path('tk_pack_builder/data/dedicated_armour_pools/korea-addon-dedicated-armour-032.ccd').read_bytes()
        output,loc=compile_traits(source,[trait])
        records=_top_level_record_map(CeoCcd.from_bytes(output).root)
        group=next(g for g in records['CEO_TABLE_POPULATE'][0].groups if _group_key(g)==trait['key'])
        self.assertEqual(_record(group,'CEO_RECORD').groups[0][0].string_value,'3k_main_ceo_category_career')
        self.assertEqual(loc['ceo_nodes_title_'+trait['key']+'_node'],'고국천왕')
    def test_validation_and_assignments(self):
        trait = sample()
        for invalid in [float('nan'), float('inf'), 0, True, '12', 10001]:
            bad = copy.deepcopy(trait); bad['effects'][0]['value'] = invalid
            with self.assertRaises(ValueError): normalize_traits([bad])
        bad = copy.deepcopy(trait); bad['effects'].append(bad['effects'][0])
        with self.assertRaises(ValueError): normalize_traits([bad])
        bad = copy.deepcopy(trait); bad['name']=''
        with self.assertRaises(ValueError): normalize_traits([bad])
        changed = copy.deepcopy(trait); changed['name']='다른 이름'
        with self.assertRaises(ValueError): normalize_traits([trait, changed])
        recipe = recipe_from_dict({'customTraits':[trait], 'characterPatches':[
            {'templateKey':'test_general','traitCeoKeys':[trait['key']]}]})
        self.assertEqual(validate_trait_assignments(recipe, [trait]), [trait])
        with self.assertRaises(ValueError): validate_trait_assignments(recipe, [])
        entry = _ceo_set_entries_for_characters([], recipe.character_patches)[0]
        self.assertEqual(entry['addCeos'], [trait['key']])
        self.assertEqual(entry['removeCeos'], [])

    def test_real_ccd_preserves_existing_definitions_and_rebuilds_stably(self):
        path = Path('tk_pack_builder/data/dedicated_armour_pools/korea-addon-dedicated-armour-032.ccd')
        source = path.read_bytes(); trait = sample()
        output, loc = compile_traits(source, [trait])
        before = _top_level_record_map(CeoCcd.from_bytes(source).root)
        after = _top_level_record_map(CeoCcd.from_bytes(output).root)
        for family in ['CEO','CEO_NODE','CEO_THRESHOLD','EFFECTS_LIST']:
            for suffix in ['CREATE','POPULATE']:
                name = family+'_TABLE_'+suffix
                old = {_group_key(g):g for g in before[name][0].groups}
                new = {_group_key(g):g for g in after[name][0].groups}
                for key, group in old.items(): self.assertEqual(group, new[key], key)
        new_group = next(g for g in after['EFFECTS_LIST_TABLE_POPULATE'][0].groups if _group_key(g)==trait['key']+'_node')
        effects = next(n for root in new_group for n in root.walk() if n.record_name=='EFFECT_INFOS_BLOCK')
        self.assertEqual(len(effects.groups),1)
        self.assertEqual(struct.unpack('<f',effects.groups[0][1].payload)[0],12)
        self.assertEqual(loc['ceo_nodes_title_'+trait['key']+'_node'],trait['name'])
        # No new random spawner, no inherited hidden original effects.
        self.assertEqual(before['SPAWNER_TABLE_CREATE'],after['SPAWNER_TABLE_CREATE'])
        self.assertEqual(before['SPAWNER_TABLE_POPULATE'],after['SPAWNER_TABLE_POPULATE'])
        repeated,_ = compile_traits(output,[trait])
        self.assertEqual(output,repeated)
        trait['effects'][0]['value']=-5
        updated,_ = compile_traits(output,[trait])
        self.assertNotEqual(output,updated)
