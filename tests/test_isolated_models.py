import hashlib
import json
import re
import unittest
import xml.etree.ElementTree as ET
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from tk_pack_builder.isolated_models import ASSET_ROOT, FIXED_DEFINITION, CAI_YAN_DEFINITION, FACE_ROOT, isolate_luji_definition


class IsolatedModelTests(unittest.TestCase):
    def test_cai_yan_alone_and_combined_generator_output(self):
        from tk_pack_builder import delta_builder as delta
        manifest = json.loads((ASSET_ROOT / 'manifest.json').read_text())
        texts = {
            'hero_water_lady_cai_yan': f'<VARIANT_MESH><SLOT name="body"><VARIANT_MESH model="{FACE_ROOT}"/></SLOT><SLOT name="hair"><VARIANT_MESH model="original_hair.wsmodel"/></SLOT></VARIANT_MESH>',
            'hero_wood_lady_lu_ji': '<VARIANT_MESH>' + ''.join(f'<SLOT name="body"><VARIANT_MESH model="{p}"/></SLOT>' for p in manifest['roots']) + '</VARIANT_MESH>',
        }
        entries = [SimpleNamespace(path='variantmeshes/variantmeshdefinitions/'+k+'.variantmeshdefinition') for k in texts]
        rows = [{'uniform_name': 'hby_mtu_lady_cai_yan_fixed', 'filename': CAI_YAN_DEFINITION},
                {'uniform_name': 'hby_mtu_lady_lu_ji_fixed', 'filename': FIXED_DEFINITION}]
        for selected in (rows[:1], rows):
            with self.subTest(models=len(selected)), tempfile.TemporaryDirectory() as tmp:
                captured = {}
                def send(command):
                    _, locals_, targets, _ = command['AddPackedFiles']
                    self.assertEqual(len(targets), len({t['File'] for t in targets}))
                    captured.update({t['File']: Path(p).read_bytes() for p, t in zip(locals_, targets)})
                    return {'data': {}}
                with patch.object(delta, 'TEMP_MODEL_ASSET_ROOT', Path(tmp)), \
                     patch.object(delta, '_uniform_model_source_candidates', return_value=[Path('source.pack')]), \
                     patch.object(delta, 'read_pfh_index', return_value=SimpleNamespace(entries=entries)), \
                     patch.object(delta, 'read_entry_bytes', side_effect=lambda _, e: texts[Path(e.path).stem].encode()):
                    delta._write_equipment_independent_model_assets(SimpleNamespace(client=SimpleNamespace(send=send)),
                        'target', {'db/agent_uniforms_tables/test': selected}, [])
                vmd = captured['variantmeshes/variantmeshdefinitions/'+CAI_YAN_DEFINITION+'.variantmeshdefinition'].decode()
                self.assertNotIn(FACE_ROOT, vmd)
                self.assertIn('original_hair.wsmodel', vmd)
                expected, assets = isolate_luji_definition(CAI_YAN_DEFINITION, texts['hero_water_lady_cai_yan'])
                self.assertEqual(vmd, expected)
                for k, v in assets.items():
                    self.assertEqual(captured[k], v)
                self.assertEqual(isolate_luji_definition(CAI_YAN_DEFINITION, vmd), (vmd, assets))

    def test_generator_writes_private_assets_and_preserves_definition_key(self):
        from tk_pack_builder import delta_builder as delta
        manifest = json.loads((ASSET_ROOT / 'manifest.json').read_text())
        original = '<VARIANT_MESH_DEFINITION>' + ''.join(
            f'<SLOT name="body"><VARIANT_MESH model="{p}"/></SLOT>'
            for p in manifest['roots']) + '</VARIANT_MESH_DEFINITION>'
        captured = {}
        def send(command):
            _, locals_, targets, _ = command['AddPackedFiles']
            captured.update({t['File']: Path(p).read_bytes() for p, t in zip(locals_, targets)})
            return {'data': {}}
        row = {'uniform_name': 'hby_mtu_lady_lu_ji_fixed', 'filename': FIXED_DEFINITION}
        entry = SimpleNamespace(path='variantmeshes/variantmeshdefinitions/hero_wood_lady_lu_ji.variantmeshdefinition')
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(delta, 'TEMP_MODEL_ASSET_ROOT', Path(tmp)), \
             patch.object(delta, '_uniform_model_source_candidates', return_value=[Path('source.pack')]), \
             patch.object(delta, 'read_pfh_index', return_value=SimpleNamespace(entries=[entry])), \
             patch.object(delta, 'read_entry_bytes', return_value=original.encode()):
            count = delta._write_equipment_independent_model_assets(
                SimpleNamespace(client=SimpleNamespace(send=send)), 'target',
                {'db/agent_uniforms_tables/test': [row]}, [])
        expected, assets = isolate_luji_definition(FIXED_DEFINITION, original)
        assets['variantmeshes/variantmeshdefinitions/'+FIXED_DEFINITION+'.variantmeshdefinition'] = expected.encode()
        self.assertEqual(captured, assets)
        self.assertEqual(count, len(assets))

    def test_complete_private_dependency_graph(self):
        manifest = json.loads((ASSET_ROOT / 'manifest.json').read_text())
        text = '<root>' + ''.join(f'<mesh path="{p}"/>' for p in manifest['roots']) + '</root>'
        result, assets = isolate_luji_definition(FIXED_DEFINITION, text)
        self.assertEqual(isolate_luji_definition(FIXED_DEFINITION, result), (result, assets))
        for name, path in manifest['files'].items():
            self.assertEqual(hashlib.sha256(assets[path]).hexdigest(), manifest['sha256'][name])
            if path.endswith(('.wsmodel', '.material')):
                xml = assets[path].decode('utf8')
                ET.fromstring(xml)
                for ref in re.findall(r'(?i)variantmeshes/[^<>\s\"\']+', xml):
                    self.assertIn(ref, assets)
                    self.assertTrue(ref.startswith('variantmeshes/hby_isolated_luji_v1/'))
                if path.endswith('.wsmodel'):
                    parts = {int(m.attrib['part_index']) for m in ET.fromstring(xml).findall('.//material')}
                    self.assertIn(parts, ({0, 1, 2, 3}, {0, 1, 2}))

    def test_other_models_unchanged(self):
        self.assertEqual(isolate_luji_definition('other_model', '<root/>'), ('<root/>', {}))

    def test_missing_root_fails_instead_of_silent_partial_pack(self):
        with self.assertRaises(ValueError):
            isolate_luji_definition(FIXED_DEFINITION, '<root/>')
