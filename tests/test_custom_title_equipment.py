import unittest

from lupa.lua51 import LuaRuntime
from tk_pack_builder.campaign_script import build_campaign_start_script
from tk_pack_builder.delta_builder import _lua_escape, _lua_string_list


class CustomTitleEquipmentTest(unittest.TestCase):
    def setUp(self):
        self.script = build_campaign_start_script([], [{
            'template': 'hero', 'saveKey': 'old_complete',
            'titleCeoKey': 'hby_custom_ceo_career_test',
            'removeCeos': [], 'addCeos': [],
        }], [], escape=_lua_escape, string_list=_lua_string_list)
        self.lua = LuaRuntime()
        self.lua.execute('''
cm={}; output=function()end
-- Three Kingdoms does not support Lua's four-argument string.find overload.
local original_find=string.find
string.find=function(s,p,...)
  if select('#',...)>0 then return nil end
  return original_find(s,p)
end
key='hby_custom_ceo_career_test'; owned=true; equipped=false
equip_calls=0; add_calls=0; remove_calls=0; reject=false
slot={}; slot_count=1
ceo={ceo_data_key=function()return key end}
query={
  has_ceo_equipped=function(self,k)return equipped and k==key end,
  all_ceos_for_category=function()return {
    num_items=function()return owned and 1 or 0 end,
    item_at=function()return ceo end} end,
  all_ceo_equipment_slots_for_category=function()return {
    num_items=function()return slot_count end,
    item_at=function()return slot end} end
}
character={ceo_management=function()return query end}
manager={
  add_ceo=function()add_calls=add_calls+1;owned=true end,
  remove_ceos=function()remove_calls=remove_calls+1;owned=false end,
  equip_ceo_in_slot=function(self,s,c)
    assert(s==slot and c==ceo)
    equip_calls=equip_calls+1
    if not reject then equipped=true end
  end
}
''')
        self.run_title = self.lua.execute(self.script + '\nreturn hby_set_character_title')

    def run_case(self):
        g = self.lua.globals()
        return self.run_title(g.character, g.manager, g.key)

    def test_owned_but_unequipped_is_repaired_without_readding(self):
        self.assertTrue(self.run_case())
        g = self.lua.globals()
        self.assertEqual((g.equip_calls, g.add_calls, g.remove_calls), (1, 0, 0))
        self.assertTrue(self.run_case())
        self.assertEqual(g.equip_calls, 1)

    def test_new_title_is_added_then_equipped(self):
        self.lua.globals().owned = False
        self.assertTrue(self.run_case())
        self.assertEqual(self.lua.globals().add_calls, 1)

    def test_silent_equip_failure_does_not_report_success(self):
        self.lua.globals().reject = True
        self.assertFalse(self.run_case())

    def test_missing_slot_does_not_report_success(self):
        self.lua.globals().slot_count = 0
        self.assertFalse(self.run_case())
        self.assertEqual(self.lua.globals().equip_calls, 0)

    def test_old_completion_marker_is_migrated(self):
        self.assertIn('save_key = "old_complete_equipped_v2"', self.script)
