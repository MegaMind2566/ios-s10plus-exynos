"""Original source-shape fixtures for opt-in N104 integration."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("n104_stage", ROOT / "scripts/ios27-n104-integration.py")
stage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stage)


class N104IntegrationTests(unittest.TestCase):
    def test_device_tree_changes_only_measured_software_traits(self):
        source = '#include "b2l_cpu_topology.h"\n' + "\n".join(old for old, _ in stage.DT_EDGES)
        source += '\ntext_prop(&w, &root, "compatible", "samsung,beyond2lte");\n'
        source += 'text_prop(&w, &arm_io, "compatible", "samsung,exynos9820");\n'
        source += 'prop(&w, &fb, "width", &c->video.width, 8);\n'
        result = stage.transform_device_tree(source)
        for old, new in stage.DT_EDGES:
            self.assertNotIn(old, result)
            self.assertIn(new, result)
        self.assertIn('"samsung,beyond2lte"', result)
        self.assertIn('"samsung,exynos9820"', result)
        self.assertIn("&c->video.width", result)
        self.assertIn('#include "b2l-ios27-profile.h"', result)

    def test_missing_duplicate_or_already_profiled_anchors_refuse(self):
        source = '#include "b2l_cpu_topology.h"\n' + "\n".join(old for old, _ in stage.DT_EDGES)
        for changed in (source.replace(stage.DT_EDGES[0][0], ""),
                        source + "\n" + stage.DT_EDGES[0][0],
                        source + '\n#include "b2l-ios27-profile.h"'):
            with self.assertRaises(stage.ProfileError):
                stage.transform_device_tree(changed)

    def test_profile_separates_source_artwork_from_supported_transport(self):
        header = stage.profile_header()
        for value in ('"iPhone12,1"', '"N104"', '"24B119"', '"27.2"', "1792U", "2U"):
            self.assertIn(value, header)
        self.assertIn('B2L_IOS27_SOURCE_GAMUT "P3"', header)
        self.assertIn('B2L_IOS27_TRANSPORT_GAMUT "sRGB"', header)
        self.assertNotIn("b2l_userspace_bootstrap=1", header)

    def test_product_id_cannot_be_read_from_a_sibling_or_a_malformed_profile(self):
        encoded = base64.b64encode(bytes(range(20))).decode("ascii")
        node = {"product": {"product-id": encoded}}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "tree.json"
            for children, model in (([{"chosen": node["product"]}], "iPhone12,1"),
                                    ([node, node], "iPhone12,1"), ([node], "iPhone13,2"),
                                    ([{"product": {"product-id": "???"}}], "iPhone12,1"),
                                    ([{"product": {"product-id": "YWJj"}}], "iPhone12,1")):
                data = json.dumps({"device-tree": {"model": model, "target-type": "N104",
                                                   "children": children}}).encode()
                path.write_bytes(data)
                with self.subTest(children=children, model=model), \
                        mock.patch.object(stage, "PRODUCT_TREE_PIN", (len(data), hashlib.sha256(data).hexdigest())), \
                        self.assertRaises(stage.ProfileError):
                    stage.read_product_id(path)

    def test_product_id_must_be_one_binary_property(self):
        source = '#include "b2l_cpu_topology.h"\n' + "\n".join(old for old, _ in stage.DT_EDGES)
        for value in (b"", bytes(19), bytes(21), "a" * 20):
            with self.subTest(value=value), self.assertRaises(stage.ProfileError):
                stage.transform_device_tree(source, product_id=value)
        with self.assertRaises(stage.ProfileError):
            stage.transform_device_tree(source + '\nprop(&w, &product, "product-id", p, 20);', product_id=bytes(20))
