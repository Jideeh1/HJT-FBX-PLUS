# SPDX-License-Identifier: GPL-3.0-or-later
# HJT FBX+ - Advanced FBX & Game Asset Importer
# Copyright (C) 2026 HJT Studio

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from hjt_fbx_plus.textures.unity import UnityMaterial, read_json_bytes  # noqa: E402


def hjt_json(render_type="Opaque", base_alpha="Mask, kept in the RGBA file"):
    tex = [
        {"slot": "_BlockMaskTex", "role": "Extra", "tiling": [1, 1], "offset": [0, 0], "empty": True},
        {"slot": "_LightTex", "role": "Lightmap", "name": "Npc_N", "file": "textures/Npc_N.png", "tiling": [1, 1], "offset": [0, 0], "empty": False},
        {"slot": "_MainTex", "role": "BaseColor", "name": "Npc_D", "file": "textures/Npc_D.png", "tiling": [2, 2], "offset": [0.5, 0], "empty": False},
        {"slot": "_MatCapTex", "role": "Extra", "name": "Eff_MatCap_011", "file": "textures/Eff_MatCap_011.png", "tiling": [1, 1], "offset": [0, 0], "empty": False},
        {"slot": "_MatCapTex2", "role": "Extra", "name": "Eff_MatCap_011", "file": "textures/Eff_MatCap_011.png", "tiling": [1, 1], "offset": [0, 0], "empty": False},
    ]
    return json.dumps({"name": "MAT_Npc_Body", "shader": "miHoYo/Character/NapAvatarNPC", "renderType": render_type,
                       "keywords": ["_MATCAP_ON"], "floats": {"_Cutoff": 0.5}, "colors": {"_Color": [1, 1, 1, 1]},
                       "textures": tex, "baseAlpha": base_alpha}).encode("utf-8")


class HjtJsonTests(unittest.TestCase):
    def test_reads_hjt_format(self):
        um = UnityMaterial.from_json(read_json_bytes(hjt_json()), "materials/MAT_Npc_Body.json")
        self.assertEqual(um.kind, "hjt")
        self.assertEqual(um.shader, "miHoYo/Character/NapAvatarNPC")
        self.assertEqual(sorted(um.textures), ["_LightTex", "_MainTex", "_MatCapTex"])  #empty + repeat dropped
        self.assertEqual(um.textures["_MainTex"]["role"], "BaseColor")
        self.assertEqual(um.textures["_MainTex"]["scale"], (2.0, 2.0))
        self.assertEqual(um.textures["_MainTex"]["offset"], (0.5, 0.0))
        self.assertEqual(um.params()["blend"], "OPAQUE")
        self.assertEqual(um.params()["alpha_threshold"], 0.5)

    def test_render_type_drives_blend(self):
        self.assertEqual(UnityMaterial.from_json(read_json_bytes(hjt_json("Transparent", "Opacity"))).params()["blend"], "BLEND")
        self.assertEqual(UnityMaterial.from_json(read_json_bytes(hjt_json("TransparentCutout"))).params()["blend"], "CLIP")

    def test_other_formats_untouched(self):
        self.assertIsNone(UnityMaterial.from_json({"name": "x"}))
        ue = UnityMaterial.from_json({"Textures": {"MainTex": "/Game/T_X_D.T_X_D"}, "Parameters": {}})
        self.assertEqual(ue.kind, "ue")


if __name__ == "__main__":
    unittest.main()
