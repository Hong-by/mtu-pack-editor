import unittest
import hashlib
import json
from pathlib import Path
from unittest.mock import patch as mock_patch
from dataclasses import replace
from PIL import Image
from tk_pack_builder.recipe import CharacterPatch
from tk_pack_builder.delta_builder import _patch_portrait_alias_assets, _find_extracted_asset

class PortraitAliasesTest(unittest.TestCase):
 def test_saved_generic_equipment_and_empty_resolve_without_overwriting_faces(self):
  root='ui/characters/isolated'
  assets=[{'path':'donor/'+name,'targetPath':root+'/'+name,'sourcePath':'donor.pack'} for name in ['stills/unitcards/face.png','stills/unitcards/large/face.png','composites/large_panel/norm/norm.png','composites/large_panel/norm/noanim.png']]
  patch=CharacterPatch('go_bakwigeo_wood',{}, {},image_assets=assets,art_overrides={'portrait':'isolated/','card':'face','fallback_composite_display':'EMPTY'})
  expanded=_patch_portrait_alias_assets(patch)
  targets={a['targetPath']:a for a in expanded}
  for name in ('EMPTY','3k_main_ancillary_armour_medium_armour_wood_and_fire_common_male'):
   self.assertEqual(targets[root+'/stills/unitcards/'+name+'.png']['path'],'donor/stills/unitcards/face.png')
   self.assertIn(root+'/composites/'+name+'/large_panel/norm/norm.png',targets)
   self.assertIn(root+'/composites/'+name+'/large_panel/norm/noanim.png',targets)
  self.assertEqual(expanded[:len(assets)],assets)
  self.assertEqual(_patch_portrait_alias_assets(replace(patch,image_assets=expanded)),expanded)
  self.assertEqual(_patch_portrait_alias_assets(replace(patch,art_overrides={})),assets)

 def test_live_card_display_key_gets_transparent_overlay_on_old_recipe(self):
  root='ui/characters/isolated'
  assets=[{'path':'donor/stills/bobbleheads/face.png','targetPath':root+'/stills/bobbleheads/faces/face.png','sourcePath':'donor.pack'}]
  item=CharacterPatch('go_bakwigeo_wood',{}, {},image_assets=assets,art_overrides={'portrait':'isolated/','card':'face','fallback_composite_display':'EMPTY'})
  expanded=_patch_portrait_alias_assets(item)
  target=root+'/stills/bobbleheads/3k_main_ancillary_armour_medium_iron_partial_common_shared_male.png'
  layer=next(a for a in expanded if a['targetPath']==target)
  with mock_patch('tk_pack_builder.delta_builder.EXTRACTED_ASSET_ROOT',Path('nonexistent-extracted-assets')):
   source=_find_extracted_asset(layer['path'],layer['sourcePath'])
  self.assertIsNotNone(source)
  with Image.open(source) as image:
   self.assertEqual(image.convert('RGBA').getchannel('A').getextrema(),(0,0))
  self.assertEqual(expanded[0],assets[0])
  self.assertEqual(_patch_portrait_alias_assets(replace(item,image_assets=expanded)),expanded)
  explicit={'path':'explicit.png','targetPath':target,'sourcePath':'explicit'}
  preserved=_patch_portrait_alias_assets(replace(item,image_assets=assets+[explicit]))
  self.assertEqual([a for a in preserved if a['targetPath']==target],[explicit])

 def test_bundled_layers_are_verified_original_transparent_stills(self):
  root=Path(__file__).resolve().parents[1]/'tk_pack_builder/data/portrait_armour_layers'
  manifest=json.loads((root/'manifest.json').read_text(encoding='utf8'))
  for suffix,blob in manifest['layers'].items():
   self.assertTrue(suffix.startswith('stills/'))
   self.assertNotIn('/faces/',suffix)
   self.assertNotIn('EMPTY',suffix)
   self.assertEqual(hashlib.sha256((root/blob).read_bytes()).hexdigest(),Path(blob).stem)
  for blob in set(manifest['layers'].values()):
   with Image.open(root/blob) as image:
    self.assertEqual(image.convert('RGBA').getchannel('A').getextrema(),(0,0))

