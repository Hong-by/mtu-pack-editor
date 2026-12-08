import unittest
from tk_pack_builder.recipe import recipe_from_dict
from tk_pack_builder.delta_builder import _apply_clone_name_culture
from tk_pack_builder.web import EQUIPMENT_SET_PRESETS, LEGENDARY_EQUIPMENT, _build_ceo_set_catalog
from tk_pack_builder.source_profiles import using

class CreationOptionsTest(unittest.TestCase):
    def test_culture_parse_and_real_name_group(self):
        for culture,group in [('han',221),('korea',342318990)]:
            clone=recipe_from_dict({'characterCloneRecipes':[{'newTemplateKey':'new','sourceTemplateKey':'base','nameCulture':culture}]}).character_clones[0]
            row={'names_group':999,'frequency':0}
            _apply_clone_name_culture(row,clone.name_culture,[{'names_group':221},{'names_group':342318990}])
            self.assertEqual(row,{'names_group':group,'frequency':1})
        with self.assertRaises(ValueError):
            _apply_clone_name_culture({},'korea',[{'names_group':221}])
        with self.assertRaises(ValueError):
            recipe_from_dict({'characterCloneRecipes':[{'newTemplateKey':'new','sourceTemplateKey':'base','nameCulture':'bogus'}]})
    def test_legacy_recipe_keeps_source_name_group(self):
        clone=recipe_from_dict({'characterCloneRecipes':[{'newTemplateKey':'new','sourceTemplateKey':'base'}]}).character_clones[0]
        row={'names_group':221,'frequency':1};_apply_clone_name_culture(row,clone.name_culture,[])
        self.assertEqual(row,{'names_group':221,'frequency':1})
    def test_legendary_sets_exist_in_all_bundled_profiles(self):
        for profile in ('vanilla-mtu-v1','190','190-korea'):
            with using(profile):
                sets=_build_ceo_set_catalog(EQUIPMENT_SET_PRESETS,{},'equipment')
                bykey={s['key']:s for s in sets}
                gold=[s for s in sets if s['key'].endswith('_legendary')]
                self.assertEqual(len(gold),5)
                for s in gold:
                    self.assertTrue(s['available'],(profile,s))
                    self.assertEqual(s['ceoKeys'][2:],bykey[s['key'].removesuffix('_legendary')]['ceoKeys'][2:])
                    self.assertTrue(all(k.endswith('_unique') for k in s['ceoKeys'][:2]))
                    self.assertFalse(any('diao_chan' in k for k in s['ceoKeys']))

if __name__=='__main__': unittest.main()
