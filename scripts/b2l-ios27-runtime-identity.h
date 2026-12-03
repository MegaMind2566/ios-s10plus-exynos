/* Original opt-in gate for a read-only diagnostic, not native app migration. */
#ifndef B2L_IOS27_RUNTIME_IDENTITY_H
#define B2L_IOS27_RUNTIME_IDENTITY_H
#include <stddef.h>
#include <string.h>
#include "b2l-ios27-profile.h"

static int b2l_ios27_option(const char *args, const char *required) {
    size_t length = strlen(required), key = (size_t)(strchr(required, '=') - required) + 1;
    unsigned matches = 0;
    while (*args) {
        while (*args == ' ') ++args;
        const char *end = strchr(args, ' ');
        if (!end) end = args + strlen(args);
        size_t bytes = (size_t)(end - args);
        if (bytes >= key && !memcmp(args, required, key)) {
            if (bytes != length || memcmp(args, required, length)) return 0;
            ++matches;
        }
        args = end;
    }
    return matches == 1;
}

static int b2l_ios27_identity(unsigned uid, const char *model, size_t model_bytes,
                            const char *args, size_t args_bytes,
                            const char *version, const char *build) {
    if (uid || !model || !args || !version || !build || !model_bytes || model_bytes > 64 ||
        !args_bytes || args_bytes > 4096 || !memchr(model, 0, model_bytes) ||
        !memchr(args, 0, args_bytes) || strcmp(model, B2L_IOS27_MODEL) ||
        strcmp(version, B2L_IOS27_VERSION) || strcmp(build, B2L_IOS27_BUILD)) return 0;
    return b2l_ios27_option(args, "b2l_userspace_bootstrap=1") &&
        b2l_ios27_option(args, "b2l_arm64e_compat=1") &&
        b2l_ios27_option(args, "cs_enforcement_disable=1") &&
        b2l_ios27_option(args, "b2l_ios27_diagnostics=1");
}
#endif
