#!/usr/bin/env python3
"""Prepare a kernel-only source profile; never build, package or access a phone."""


SUPPORTED_PROFILE = "kernel-only"
PROFILE_HEADER_NAME = "b2l_kernel_build_profile.h"
PROFILE_HEADER = """/* Generated kernel-only preparation profile; not a payload. */
#ifndef B2L_KERNEL_BUILD_PROFILE_H
#define B2L_KERNEL_BUILD_PROFILE_H
#ifdef B2L_WITH_USERSPACE_BOOTSTRAP
#error "The preparation profile must not be overridden"
#endif
#define B2L_WITH_USERSPACE_BOOTSTRAP 0
#endif
"""


class PreparationError(Exception):
    """A fixed error code, not raw subprocess output or a private path."""


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise PreparationError("source_anchor_mismatch")
    return source.replace(old, new, 1)


def transform_persona(source):
    if PROFILE_HEADER_NAME in source:
        raise PreparationError("source_already_profiled")
    source = replace_once(
        source, "#ifndef B2L_PERSONA_HOST_TEST\n#include <sys/param.h>",
        f'#include "{PROFILE_HEADER_NAME}"\n'
        "#ifndef B2L_PERSONA_HOST_TEST\n#include <sys/param.h>",
    )
    for body in ('#include "b2l_userspace_seed.h"', "    b2l_userspace_before_init();"):
        source = replace_once(
            source, f"#ifndef B2L_PERSONA_HOST_TEST\n{body}\n#endif",
            "#if !defined(B2L_PERSONA_HOST_TEST) && B2L_WITH_USERSPACE_BOOTSTRAP\n"
            f"{body}\n#endif",
        )
    return source


def transform_exec(source):
    if PROFILE_HEADER_NAME in source:
        raise PreparationError("source_already_profiled")
    source = replace_once(
        source, '#include "b2l_exec_bootstrap_cache.h"',
        f'#include "{PROFILE_HEADER_NAME}"\n'
        '#if B2L_WITH_USERSPACE_BOOTSTRAP\n#include "b2l_exec_bootstrap_cache.h"\n#endif',
    )
    body = (
        "\terror = b2l_exec_bootstrap_cache(imgp, new_ptr_size);\n"
        "\tif (error) goto bad;"
    )
    return replace_once(
        source, f"#if defined(ARM64_BOARD_CONFIG_B2L)\n{body}\n#endif",
        "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
        f"#if B2L_WITH_USERSPACE_BOOTSTRAP\n{body}\n#endif\n#endif",
    )
