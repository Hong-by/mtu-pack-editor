import json
import tempfile
import unittest
from pathlib import Path
from tk_pack_builder.internal_materials import MaterialPackSession
from tk_pack_builder.recipe import CharacterPatch
from tk_pack_builder.delta_builder import _collect_character_patch_rows

class GenderModelPatchTest(unittest.TestCase):
    def test_donor_art_is_copied_without_changing_either_source(self):
        rows = {
            "ceo_initial_datas": [{"key":"3k_main_ceo_initial_data_character_generic_water_female"}],
            "character_generation_templates": [{"key":"3k_main_template_historical_cao_cao_hero_earth", "is_male":True, "art_set_override":"male"}],
            "character_generation_template_game_mode_details": [{"character_generation_template":"3k_main_template_historical_cao_cao_hero_earth", "game_mode":"romance", "initial_ceos":"old"}],
            "campaign_character_art_sets": [{"art_set_id":"male", "is_male":True}, {"art_set_id":"female", "is_male":False}],
            "campaign_character_arts": [{"art_set_id":key, "age":16, "level":0, "season":"none", "id":i, "uniform":key+"_model", "has_come_of_age":True} for i,key in enumerate(["male","female"],1)],
        }
        payload = {"tables":{f"db/{key}_tables/test":{"db":{"table":{"definition":{"fields":[]},"table_data":[]}},"rows":value} for key,value in rows.items()}, "loc":{}, "assets":{}}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"source.json"
            path.write_text(json.dumps(payload),encoding="utf-8")
            session=MaterialPackSession.open(path)
            output={}
            _collect_character_patch_rows(session,[CharacterPatch(template_key="3k_main_template_historical_cao_cao_hero_earth", template_overrides={"is_male":False,"art_set_override":"private_female"},detail_overrides={"romance":{"initial_ceos":"3k_main_ceo_initial_data_character_generic_water_female"}},art_set_source_id="female",art_set_overrides={"is_male":False})],{},output,{})
        flat=[r for values in output.values() for r in values]
        self.assertTrue(any(r.get("key")=="3k_main_template_historical_cao_cao_hero_earth" and r.get("is_male") is False for r in flat))
        self.assertTrue(any(r.get("art_set_id")=="private_female" and r.get("uniform")=="female_model" for r in flat))
        self.assertFalse(any(r.get("art_set_id") in ("male","female") for r in flat))
        self.assertTrue(any(r.get("initial_ceos")=="3k_main_ceo_initial_data_character_generic_water_female" for r in flat))
        self.assertTrue(rows["character_generation_templates"][0]["is_male"])
