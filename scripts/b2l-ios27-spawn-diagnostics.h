/* Observe PID 1's native posix_spawn boundaries for fixed startup targets. */
struct b2l_ios27_spawn_sample {
    const char *role;
    unsigned attempt;
};

static struct b2l_ios27_spawn_sample
b2l_ios27_spawn_begin(user_addr_t path)
{
    static const struct {
        const char *path;
        const char *role;
    } targets[] = {
        { "/Applications/Setup.app/Setup", "Setup" },
        { "/System/Library/CoreServices/SpringBoard.app/SpringBoard", "SpringBoard" },
        { "/usr/libexec/backboardd", "backboardd" },
        { "/usr/libexec/logd", "logd" },
        { "/usr/libexec/lsd", "lsd" },
        { "/usr/libexec/runningboardd", "runningboardd" },
        { "/System/Library/PrivateFrameworks/SetupAssistant.framework/budd", "budd" },
    };
    static unsigned attempts[sizeof(targets) / sizeof(targets[0])];
    struct b2l_ios27_spawn_sample sample = { 0 };
    int enabled = 0;
    char name[96];
    size_t copied;
    if (proc_selfpid() != 1 || !PE_parse_boot_argn("b2l_diag", &enabled, sizeof(enabled)) ||
        enabled != 1 || copyinstr(path, name, sizeof(name), &copied)) {
        return sample;
    }

    for (unsigned i = 0; i < sizeof(targets) / sizeof(targets[0]); ++i) {
        if (strcmp(name, targets[i].path) != 0) {
            continue;
        }
        unsigned count = __atomic_load_n(&attempts[i], __ATOMIC_RELAXED);
        while (count < 4) {
            if (__atomic_compare_exchange_n(&attempts[i], &count, count + 1,
                false, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) {
                sample.role = targets[i].role;
                sample.attempt = count + 1;
                printf("B2L IOS27 SPAWN: phase=entry role=%s attempt=%u continuous_ticks=%llu\n",
                    sample.role, sample.attempt, (unsigned long long)mach_continuous_time());
                break;
            }
        }
        break;
    }
    return sample;
}

static void
b2l_ios27_spawn_end(struct b2l_ios27_spawn_sample sample, int error, bool image_attempted, bool exec_done)
{
    if (sample.role != NULL) {
        printf("B2L IOS27 SPAWN: phase=return role=%s attempt=%u continuous_ticks=%llu "
            "error=%d image_attempted=%d exec_done=%d\n", sample.role, sample.attempt,
            (unsigned long long)mach_continuous_time(), error, image_attempted, exec_done);
    }
}
