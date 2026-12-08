import json
import unittest

from tk_pack_builder.delta_builder import _collect_character_patch_rows, _db_with_rows, _decoded_rows_from_db
from tk_pack_builder.internal_materials import MaterialPackSession
from tk_pack_builder.recipe import CharacterPatch
from tk_pack_builder.source_profiles import using, directory


class OptionalNameTitlesTest(unittest.TestCase):
    def test_colour_columns_do_not_shift_faction_references(self):
        fields = [{'name': 'key'}, *[{'name': 'colour_' + c, 'is_part_of_colour': 1} for c in 'rgb'], {'name': 'culture'}]
        db = {'table': {'definition': {'fields': fields}, 'table_data': [
            [{'StringU8': 'goguryeo'}, {'StringU8': 'korea'}, {'ColourRGB': '76191A'}]]}}
        decoded = _decoded_rows_from_db(db)
        self.assertEqual(decoded[0]['culture'], 'korea')
        self.assertEqual(decoded[0]['__colour_1_hex'], '76191A')
        self.assertEqual(_db_with_rows(db, decoded), db)

    def test_gogukcheon_title_has_original_effects_in_both_profiles(self):
        for profile in ('190', '190-korea'):
            catalog = json.loads((directory(profile) / 'assembly_kit_title_effects.ko.json').read_text(encoding='utf-8'))
            title = next(t for t in catalog if t['ceoKey'] == '3k_main_ceo_career_historical_gogukcheon')
            self.assertEqual(title['title'], '관대한 왕')
            effects = {r['effectKey']: r for r in title['effectRows']}
            self.assertEqual(effects['3k_main_effect_character_attribute_instinct_mod']['value'], 20)
            self.assertEqual(effects['3k_main_effect_force_all_campaign_recruitment_cost_all']['value'], -10)

    def test_existing_gouru_name_survives_legacy_name_and_raw_name_overrides(self):
        with using('190-korea'):
            session = MaterialPackSession.open(directory() / 'materials.v015.json')
            output, loc = {}, {}
            key = 'ironic_template_historical_go_uru_ironic_hero_earth'
            _collect_character_patch_rows(session, [CharacterPatch(
                template_key=key, display_name='Changed legacy name',
                template_overrides={'forename': 999, 'family_name': 999},
                detail_overrides={},
            )], {}, output, loc)
            row = next(r for path, rows in output.items()
                       if '/character_generation_templates_tables/' in path
                       for r in rows if r['key'] == key)
            self.assertEqual(row['forename'], 7654352)
            self.assertEqual(row['family_name'], 7654341)
            self.assertFalse(any('/names' in p or '/name_orders_' in p or '/faction_to_name_groups_' in p for p in output))
            self.assertEqual(loc, {})


if __name__ == '__main__':
    unittest.main()
