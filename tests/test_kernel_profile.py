"""Profile logic uses minimal original fixtures; real-source checks are separate."""

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_kernel", ROOT / "scripts/prepare-kernel.py")
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)

# Only the integration seams are represented, not a substitute kernel/payload.
PERSONA = (
    "/* fixture notice must survive */\n"
    "#ifndef B2L_PERSONA_HOST_TEST\n#include <sys/param.h>\n#endif\n"
    "#ifndef B2L_PERSONA_HOST_TEST\n"
    '#include "b2l_userspace_seed.h"\n#endif\n'
    "void b2l_persona_before_init(void)\n{\n"
    "#ifndef B2L_PERSONA_HOST_TEST\n    b2l_userspace_before_init();\n#endif\n"
    "    preserve_persona();\n}\n"
)
EXEC = (
    "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
    '#include "b2l_exec_graphics_diag.h"\n'
    '#include "b2l_exec_bootstrap_cache.h"\n#endif\n'
    "void fixture(void)\n{\n"
    "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
    "\terror = b2l_exec_bootstrap_cache(imgp, new_ptr_size);\n"
    "\tif (error) goto bad;\n#endif\n"
    "    preserve_exec();\n}\n"
)


class KernelProfileTests(unittest.TestCase):
    def test_persona_preserves_notice_and_nonbootstrap_work(self):
        result = profile.transform_persona(PERSONA)
        self.assertIn("/* fixture notice must survive */", result)
        self.assertIn("preserve_persona();", result)
        self.assertIn('#include "b2l_kernel_build_profile.h"', result)
        self.assertIn(
            "#if !defined(B2L_PERSONA_HOST_TEST) && B2L_WITH_USERSPACE_BOOTSTRAP\n"
            '#include "b2l_userspace_seed.h"\n#endif', result
        )
        self.assertIn(
            "#if !defined(B2L_PERSONA_HOST_TEST) && B2L_WITH_USERSPACE_BOOTSTRAP\n"
            "    b2l_userspace_before_init();\n#endif", result
        )

    def test_exec_guards_both_include_and_call_without_changing_error_handling(self):
        result = profile.transform_exec(EXEC)
        self.assertIn("preserve_exec();", result)
        self.assertIn('#include "b2l_exec_graphics_diag.h"', result)
        self.assertIn(
            '#include "b2l_kernel_build_profile.h"\n'
            "#if B2L_WITH_USERSPACE_BOOTSTRAP\n"
            '#include "b2l_exec_bootstrap_cache.h"\n#endif', result
        )
        self.assertIn(
            "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
            "#if B2L_WITH_USERSPACE_BOOTSTRAP\n"
            "\terror = b2l_exec_bootstrap_cache(imgp, new_ptr_size);\n"
            "\tif (error) goto bad;\n#endif\n#endif", result
        )

    def test_generated_profile_is_explicit_not_a_payload_or_fake_service(self):
        self.assertIn("#define B2L_WITH_USERSPACE_BOOTSTRAP 0", profile.PROFILE_HEADER)
        self.assertIn("#error", profile.PROFILE_HEADER)
        self.assertNotIn("b2l_apps_cache_is_ready", profile.PROFILE_HEADER)
        self.assertNotIn("unsigned char", profile.PROFILE_HEADER)

    def test_changed_duplicate_and_already_profiled_sources_refuse(self):
        for transform, source, anchor in (
            (profile.transform_persona, PERSONA, '#include "b2l_userspace_seed.h"'),
            (profile.transform_exec, EXEC, '#include "b2l_exec_bootstrap_cache.h"'),
        ):
            for invalid in (
                source.replace(anchor, "unexpected_source();"),
                source + source,
                transform(source),
            ):
                with self.subTest(transform=transform.__name__):
                    with self.assertRaises(profile.PreparationError):
                        transform(invalid)

    def test_transformations_do_not_claim_to_enable_a_full_bootstrap_profile(self):
        self.assertEqual(profile.SUPPORTED_PROFILE, "kernel-only")
        for transform, source in (
            (profile.transform_persona, PERSONA), (profile.transform_exec, EXEC)
        ):
            self.assertNotIn("return 0;", transform(source))
            self.assertNotIn("b2l_apps_executable[", transform(source))


if __name__ == "__main__":
    unittest.main()
