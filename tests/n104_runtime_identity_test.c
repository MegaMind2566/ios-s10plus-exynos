/* Original bounded runtime-gate controls, never Apple code or a device probe. */
#include <assert.h>
#include <string.h>
#include "../scripts/b2l-ios27-runtime-identity.h"

int main(void) {
    const char *args = "b2l_userspace_bootstrap=1 b2l_arm64e_compat=1 cs_enforcement_disable=1 b2l_ios27_diagnostics=1";
    assert(b2l_ios27_identity(0, "iPhone12,1", 11, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(501, "iPhone12,1", 11, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone17,2", 11, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, args, strlen(args)+1, "27.2", "23G90"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, args, strlen(args)+1, "26.6.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 0, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 9, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, args, strlen(args), "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 65, args, strlen(args)+1, "27.2", "24B119"));
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, args, 4097, "27.2", "24B119"));
    const char *bad = "b2l_userspace_bootstrap=1 b2l_arm64e_compat=1 cs_enforcement_disable=1 xb2l_ios27_diagnostics=1";
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, bad, strlen(bad)+1, "27.2", "24B119"));
    bad = "b2l_userspace_bootstrap=1 b2l_arm64e_compat=1 cs_enforcement_disable=1 b2l_ios27_diagnostics=10";
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, bad, strlen(bad)+1, "27.2", "24B119"));
    bad = "b2l_userspace_bootstrap=1 b2l_arm64e_compat=1 cs_enforcement_disable=1";
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, bad, strlen(bad)+1, "27.2", "24B119"));
    bad = "b2l_userspace_bootstrap=1 b2l_userspace_bootstrap=0 b2l_arm64e_compat=1 cs_enforcement_disable=1 b2l_ios27_diagnostics=1";
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, bad, strlen(bad)+1, "27.2", "24B119"));
    bad = "b2l_userspace_bootstrap=1 b2l_arm64e_compat=1 cs_enforcement_disable=1 b2l_ios27_diagnostics=1 b2l_ios27_diagnostics=1";
    assert(!b2l_ios27_identity(0, "iPhone12,1", 11, bad, strlen(bad)+1, "27.2", "24B119"));
    return 0;
}
