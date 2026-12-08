import json
import subprocess
import unittest
from tk_pack_builder.recipe import recipe_from_dict
from tk_pack_builder.delta_builder import _ceo_set_entries_for_characters
from tk_pack_builder.source_profiles import using


class CloneTitlePipelineTest(unittest.TestCase):
    def test_frontend_title_survives_generic_initial_ceos_and_gets_new_save_key(self):
        # Run the actual frontend serializer, then the actual server recipe/parser.
        js = '''
const fs=require('node:fs'),vm=require('node:vm');
const c=vm.createContext({compactObject:x=>x});
vm.runInContext(fs.readFileSync('web/app-recipe.js','utf8'),c);
console.log(JSON.stringify(['zhang_xingcai','zou_yuan','bian_huilan','lu_ji'].map(x=>{
 const title={titleCeoKey:'3k_mtu_ceo_career_historical_lady_'+x};
 return {newTemplateKey:'test_'+x,sourceTemplateKey:'source_'+x,
 detailOverrides:{romance:{initial_ceos:'3k_main_ceo_initial_data_character_generic_f_water_general'}},
 ...c.titleCeoRecipeFields(title,title,true)};
})));
'''
        rows = json.loads(subprocess.check_output(['node','-e',js],text=True,encoding='utf8'))
        with using('190-korea'):
            clones = recipe_from_dict({'characterCloneRecipes':rows}).character_clones
            entries = _ceo_set_entries_for_characters(clones,[])
            self.assertEqual(len(entries),4)
            for row,clone,entry in zip(rows,clones,entries):
                self.assertEqual(clone.title_ceo_key,row['titleCeoKey'])
                self.assertEqual(entry['titleCeoKey'],row['titleCeoKey'])
                self.assertEqual(entry['addCeos'],[])
                self.assertEqual(entry['removeCeos'],[])
                self.assertTrue(entry['saveKey'])

if __name__ == '__main__':
    unittest.main()
