"""Original source-shape fixtures for opt-in N104 integration."""
import importlib.util
from pathlib import Path
import unittest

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
