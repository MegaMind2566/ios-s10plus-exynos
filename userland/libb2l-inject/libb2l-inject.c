/* SPDX-License-Identifier: BSD-2-Clause
 *
 * libb2l-inject.dylib -- the payload the kernel's b2l_exec_inject hook inserts
 * into backboardd on iOS 27.2 (24B119) when booted with b2l_inject=1
 * (see scripts/ios27-root-build.py, transform_exec_inject). Fase 0a spike.
 *
 * Original code. It calls only Apple's own public/stub APIs (no Apple binary is
 * redistributed). Two jobs, deliberately minimal so the spike reads cleanly:
 *
 *   1. Prove the mechanism. The constructor writes a marker file under
 *      /private/var/tmp that a later TWRP read can find: if it exists, the
 *      kernel's DYLD_INSERT_LIBRARIES reached dyld, dyld honoured it on the
 *      backboardd platform binary (AMFI stand-in permitting), the unsigned
 *      dylib mapped, and its constructor ran. That is the whole of Fase 0a's
 *      question and it does not depend on the log pipeline.
 *
 *   2. Attempt the real fix. In backboardd, start libEDR's server in-process so
 *      CoreAnimation stops waiting out libEDR's timeout while holding its
 *      display-thread lock (our boot showed 9,268 "EDR retry" events). This is
 *      the self-contained half of HakiOS inject.c's backboardd work; the Metal
 *      device removal and CA::WindowServer vtable fixes are Fase 0b.
 *
 * Build for arm64e 24B119 on the CI macOS runner (see README.md): build arm64
 * with chained fixups, set the Mach-O cpu subtype to arm64e, then ldid -S.
 */
#include <dlfcn.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/time.h>

/* backboardd has no stdout/stderr that survives; write() to fd 2 is still
 * captured by the log pipeline when present, and the marker file is the
 * pipeline-independent proof. */
static void
say(const char *format, ...)
{
	char line[256];
	va_list ap;
	int n;

	va_start(ap, format);
	n = vsnprintf(line, sizeof(line), format, ap);
	va_end(ap);
	if (n < 0) {
		return;
	}
	if (n > (int)sizeof(line) - 1) {
		n = (int)sizeof(line) - 1;
	}
	(void)write(2, line, (size_t)n);
}

/* The pipeline-independent proof that this constructor ran in this process. */
static void
drop_marker(const char *who)
{
	char path[128];
	struct timeval tv = {0, 0};

	(void)gettimeofday(&tv, NULL);
	(void)snprintf(path, sizeof(path), "/private/var/tmp/b2l-inject-ran-%d.txt", (int)getpid());

	int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
	if (fd < 0) {
		/* /private/var/tmp may not be writable this early; fall back to /tmp. */
		(void)snprintf(path, sizeof(path), "/tmp/b2l-inject-ran-%d.txt", (int)getpid());
		fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
	}
	if (fd >= 0) {
		char line[192];
		int n = snprintf(line, sizeof(line),
		    "b2l-inject: constructor ran in %s pid %d at %lld.%06d\n",
		    who, (int)getpid(), (long long)tv.tv_sec, (int)tv.tv_usec);
		if (n > 0) {
			(void)write(fd, line, (size_t)(n > (int)sizeof(line) ? (int)sizeof(line) : n));
		}
		(void)close(fd);
	}
}

/*
 * libEDR's server, which tells CoreAnimation the display's headroom. On an
 * iPhone CoreBrightness starts it inside the window server once it has a
 * display; here there is none, so nothing serves com.apple.libEDR.Notification
 * and CoreAnimation asks for a client with timeout 0 every frame. Starting the
 * server in-process, before CoreAnimation's first question, answers it. (Same
 * two libEDR entry points CoreBrightness uses; headroom for main display 1.)
 */
static void
edr_server_start(void)
{
	void *edr = dlopen("/System/Library/PrivateFrameworks/libEDR.framework/libEDR", RTLD_NOW);
	void (*start)(void) = edr != NULL ? (void (*)(void))dlsym(edr, "EDRServerStartService") : NULL;
	void (*add_main)(uint32_t) = edr != NULL ? (void (*)(uint32_t))dlsym(edr, "EDRServerAddMainDisplay") : NULL;

	if (start == NULL || add_main == NULL) {
		say("b2l-inject: no libEDR server to start (%s)\n",
		    edr == NULL ? dlerror() : "its functions are missing");
		return;
	}
	start();
	add_main(1);
	say("b2l-inject: libEDR server started for display 1\n");
}

__attribute__((constructor))
static void
b2l_inject_init(void)
{
	const char *who = getprogname();

	if (who == NULL) {
		who = "(unknown)";
	}
	drop_marker(who);
	say("b2l-inject: loaded into %s\n", who);

	if (strcmp(who, "backboardd") == 0) {
		edr_server_start();
	}
}
