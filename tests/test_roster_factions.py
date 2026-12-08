import unittest
from tk_pack_builder.web import _attach_roster_factions
from tk_pack_builder.source_profiles import using

class RosterFactionTests(unittest.TestCase):
    def test_exact_template_links_multiple_factions_and_unknown(self):
        chars=[{'key':'go_yeonu'}, {'key':'unmapped'}]
        tables={'start_pos_factions':[{'ID':'1','faction':'goguryeo'},{'ID':'2','faction':'baekje'}],
                'start_pos_characters':[{'template':'go_yeonu','faction':'1'},
                    {'template':'go_yeonu','faction':'1'},{'template':'go_yeonu','faction':'2'},
                    {'template':'unmapped','faction':'missing'}]}
        _attach_roster_factions(chars,tables,{'factions_screen_name_goguryeo':'고구려'})
        self.assertEqual(chars[0]['rosterFactions'],[{'key':'baekje','label':'baekje'},{'key':'goguryeo','label':'고구려'}])
        self.assertEqual(chars[1]['rosterFactions'],[])

    def test_vanilla_190_fallback_and_unknown_mtu_character(self):
        chars = [{'key': '3k_main_template_historical_jian_yong_hero_metal'},
                 {'key': '3k_mtu_template_not_in_official_startpos'}]
        with using('vanilla-mtu-v1'):
            _attach_roster_factions(chars, {}, {'factions_screen_name_3k_main_faction_liu_bei': '유비'})
        self.assertEqual(chars[0]['rosterFactions'], [{'key': '3k_main_faction_liu_bei', 'label': '유비'}])
        self.assertEqual(chars[1]['rosterFactions'], [])

    def test_mod_profile_does_not_inherit_vanilla_startpos(self):
        for profile in ('190', '190-korea'):
            chars = [{'key': '3k_main_template_historical_jian_yong_hero_metal'}]
            with using(profile):
                _attach_roster_factions(chars, {}, {})
            self.assertEqual(chars[0]['rosterFactions'], [])

    def test_explicit_startpos_takes_precedence_over_fallback(self):
        key = '3k_main_template_historical_jian_yong_hero_metal'
        chars = [{'key': key}]
        tables = {'start_pos_factions': [{'ID': '1', 'faction': 'custom'}],
                  'start_pos_characters': [{'template': key, 'faction': '1'}]}
        with using('vanilla-mtu-v1'):
            _attach_roster_factions(chars, tables, {'factions_screen_name_custom': '사용자 진영'})
        self.assertEqual(chars[0]['rosterFactions'], [{'key': 'custom', 'label': '사용자 진영'}])

    def test_event_recruit_uses_frontend_foreign_keys_not_names(self):
        chars = [{'key':'eul_paso'}, {'key':'unmapped'}]
        tables = {
            'frontend_faction_to_frontend_faction_leaders': [
                {'campaign_key':'3k_main_campaign_map','frontend_faction':'goguryeo','frontend_faction_leader':'leader'},
                {'campaign_key':'8p_start_pos','frontend_faction':'other','frontend_faction_leader':'leader'}],
            'frontend_faction_leader_unique_characters': [
                {'frontend_faction_leader':'leader','frontend_character':'intro_entry'}],
            'frontend_characters':[{'key':'intro_entry','character_generation_template':'eul_paso'}],
        }
        with using('190-korea'):
            _attach_roster_factions(chars,tables,{'factions_screen_name_goguryeo':'고구려'})
        self.assertEqual(chars[0]['rosterFactions'],[{'key':'goguryeo','label':'고구려'}])
        self.assertEqual(chars[1]['rosterFactions'],[])
