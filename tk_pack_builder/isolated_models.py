"""Private dependencies for MTU assemblies sharing the original Diaochan mesh."""
import json
import re
from pathlib import Path

ASSET_ROOT = Path(__file__).parent / "data" / "isolated_luji"
FIXED_DEFINITION = "hby_mtu_hero_wood_lady_lu_ji_fixed"
CAI_YAN_DEFINITION = "hby_mtu_hero_water_lady_cai_yan_fixed"
FACE_ROOT = "variantmeshes/_variantmodels/character/human/female/mh/heroes/face/diaochan_face.wsmodel"


def isolate_luji_definition(definition: str, text: str) -> tuple[str, dict[str, bytes]]:
    if definition not in (FIXED_DEFINITION, CAI_YAN_DEFINITION):
        return text, {}
    manifest = json.loads((ASSET_ROOT / "manifest.json").read_text(encoding="utf-8"))
    roots = manifest["roots"]
    if definition == CAI_YAN_DEFINITION:
        roots = {FACE_ROOT: roots[FACE_ROOT]}
    for original, private in roots.items():
        pattern = re.escape(original).replace("/", r"[/\\]")
        text, count = re.subn(pattern, lambda _: private, text, flags=re.IGNORECASE)
        if not count and private.lower() not in text.lower():
            raise ValueError(f"{definition} model root missing: {original}")
    assets = {target: (ASSET_ROOT / filename).read_bytes()
              for filename, target in manifest["files"].items()}
    # Include the whole dependency graph of the selected roots, not unrelated
    # Lu Ji body components when generating Cai Yan alone.
    selected = {}
    pending = list(roots.values())
    while pending:
        path = pending.pop()
        if path in selected:
            continue
        selected[path] = assets[path]
        if path.endswith((".wsmodel", ".material", ".xml")):
            pending.extend(re.findall(r'variantmeshes/hby_isolated_luji_v1/[^<>\s\"\']+',
                                      assets[path].decode("utf-8")))
    return text, selected
