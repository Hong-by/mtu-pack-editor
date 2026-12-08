'use strict';
const CUSTOM_TRAIT_PRESETS = [
  {
    "trait": {
      "key": "hby_custom_ceo_career_gogukcheon",
      "name": "고국천왕",
      "description": "나라의 기틀을 다지고 백성과 군사의 마음을 하나로 모으는 군주.",
      "effects": [
        {
          "effectKey": "3k_main_effect_character_attribute_expertise_mod",
          "scopeKey": "character_to_character_own",
          "value": 30
        },
        {
          "effectKey": "3k_main_effect_character_attribute_instinct_mod",
          "scopeKey": "character_to_character_own",
          "value": 30
        },
        {
          "effectKey": "3k_main_effect_character_attribute_resolve_mod",
          "scopeKey": "character_to_character_own",
          "value": 30
        },
        {
          "effectKey": "3k_main_effect_character_attribute_authority_mod",
          "scopeKey": "character_to_character_own",
          "value": 40
        },
        {
          "effectKey": "3k_main_effect_province_corruption",
          "scopeKey": "character_minister_to_province_factionwide",
          "value": -100
        },
        {
          "effectKey": "3k_main_effect_faction_trait_tigers_fury_sun_jian",
          "scopeKey": "character_minister_to_force_factionwide",
          "value": 100
        },
        {
          "effectKey": "3k_main_effect_unit_stats_melee_damage_mod_fire_units",
          "scopeKey": "character_minister_to_force_factionwide",
          "value": 15
        },
        {
          "effectKey": "3k_main_effect_force_all_campaign_movement_range",
          "scopeKey": "character_minister_to_force_factionwide",
          "value": 20
        },
        {
          "effectKey": "3k_main_character_wealth",
          "scopeKey": "character_to_character_own",
          "value": 2
        },
        {
          "effectKey": "3k_main_skill_attack_rate",
          "scopeKey": "character_to_character_own",
          "value": 10
        },
        {
          "effectKey": "3k_main_effect_character_num_lives",
          "scopeKey": "character_to_character_own",
          "value": 3
        },
        {
          "effectKey": "3k_main_effect_characters_satisfaction",
          "scopeKey": "character_to_character_own_factionwide",
          "value": 50
        }
      ],
      "kind": "title"
    },
    "template": "hby_template_ironic_template_historical_yalu_hero_fire_14_14"
  }
];
