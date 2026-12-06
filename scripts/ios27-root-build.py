#!/usr/bin/env python3
"""Compile a matched diagnostic-root kernel/helper; no phone or binary export."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parent = load("root_guarded_build", "ios27-spawn-build.py")
base = parent.base
profile = load("root_source_profile", "prepare-ios27-root.py")
diagnostic = load("root_diagnostic_build", "ios27-diagnostic-build.py")
ufs = load("root_ufs_read_sync", "ios27-ufs-read-sync.py")
LOCKDOWN_SOURCE_SHA256 = "9c04766eec41ae0ee8749ab698d605604f600ccb37f6d181e2d673f3fba04dcf"
INSTALLED_HELPER_BYTES = 69200
INSTALLED_HELPER_SHA256 = "70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e"
FRAMEBUFFER_SWAP_PATH = "iokit/Kernel/arm/B2LFramebuffer.cpp"
FRAMEBUFFER_SWAP_ORIGINAL_SHA256 = "751d0682409199ee391593b475ea3358f52f63b4dff3b49b954339964a404735"
FRAMEBUFFER_SWAP_ADAPTED_SHA256 = "1f6a39792b33caa3a4e40bd0fc1db0fc54474f073ff2ca8c62d7b4d62637b2ca"
FRAMEBUFFER_BEARSSL_MIRROR = "https://github.com/status-im/BearSSL.git"

VOLUME_COMMON_ATTRIBUTES = "\t\tvs.f_attributes.validattr.commonattr |= VFS_DFLT_ATTR_CMN;\n"
HFS_EXTENDED_ATTRIBUTES = """#if defined(ARM64_BOARD_CONFIG_B2L)
		/* CoreServicesInternal in 24B119 filters its extended attributes
		 * by this volume mask. VFS already supplies these two values. */
		if ((options & FSOPT_ATTR_CMN_EXTENDED) && (vfs_flags(mnt) & MNT_ROOTFS) &&
		    strcmp(vfs_statfs(mnt)->f_fstypename, "hfs") == 0) {
			vs.f_attributes.validattr.forkattr |= ATTR_CMNEXT_REALDEVID | ATTR_CMNEXT_LINKID;
		}
#endif
"""
FIRST_FRAME = (
    '            if(shown&&!fConsolePaused){b2l_early_gui_present();fConsolePaused=true;'
    'IOLog("B2L FB: first IOSurface frame copied to physical scanout\\n");}\n'
    '            __asm__ volatile("dsb sy":::"memory");\n'
    '            IOLockUnlock(fLock);\n'
)
TIMED_FIRST_FRAME = """            const bool firstCopy = shown && !fConsolePaused;
            if (firstCopy) {
                b2l_early_gui_present();
                fConsolePaused = true;
                IOLog("B2L FB: first IOSurface frame copied to physical scanout\\n");
            }
            __asm__ volatile("dsb sy":::"memory");
            IOLockUnlock(fLock);
            if (firstCopy) {
                const uint64_t ticks = mach_continuous_time();
                uint64_t perf[6];
                b2l_arm64e_perf_snapshot(perf);
                IOLog("B2L IOS27 STARTUP: phase=scanout continuous_ticks=%llu samples=%llu "
                    "wrapper_ns=%llu vm_ns=%llu hash_ns=%llu\\n",
                    (unsigned long long)ticks, (unsigned long long)perf[0],
                    (unsigned long long)perf[1], (unsigned long long)perf[2], (unsigned long long)perf[3]);
            }
"""
HFS_ATTRIBUTE_EDITS = {
    "bsd/vfs/vfs_attrlist.c": (
        "ac3fe4827e77cd0f98af117e0107e8788723435490b7b4a514d12c666b225fc3",
        ((VOLUME_COMMON_ATTRIBUTES, VOLUME_COMMON_ATTRIBUTES + HFS_EXTENDED_ATTRIBUTES),),
    ),
    "bsd/kern/bsd_init.c": (
        "94be8ae50d2aa16ea44bbbe34cb9075e1f8bc2222edb19f269fb17495c706cd2",
        (
            ("#include <kern/clock.h>\n", "#include <kern/clock.h>\n#include <mach/mach_time.h>\n"),
            ("\tb2l_persona_before_init();\n",
             "\tb2l_persona_before_init();\n"
             '\tprintf("B2L IOS27 STARTUP: phase=before_init continuous_ticks=%llu\\n",\n'
             "\t    (unsigned long long)mach_continuous_time());\n"),
        ),
    ),
    FRAMEBUFFER_SWAP_PATH: (
        FRAMEBUFFER_SWAP_ADAPTED_SHA256,
        (
            ("#include <arm64/b2l_diag.h>\n",
             "#include <arm64/b2l_diag.h>\n#include <arm64/b2l_arm64e_compat.h>\n#include <mach/mach_time.h>\n"),
            (FIRST_FRAME, TIMED_FIRST_FRAME),
        ),
    ),
}
HFS_ATTRIBUTE_PREPARED_SHA256 = {
    "bsd/vfs/vfs_attrlist.c": "3f2783088235f921800d22fbf535d0f07afc80e64f2ea44a92b765814f8626f2",
    "bsd/kern/bsd_init.c": "7fd5b62455174ec6b50d97ad67861bce3a5082e035c57468acd63a5d0fc69356",
    FRAMEBUFFER_SWAP_PATH: "a349218b614b337f808ee6f5cc9fa6923e31d954bd0a17fd7614bd8acf6ff17e",
}
SOFTWARE_EDR_CACHE_SHA256 = "59ea527533555bbc4cc8c0c9e6f20cd337b0ad4edb931940f714ed7bcfbc40cf"
BOOTSTRAP_PIN_HEADER = "bsd/kern/b2l-ios27-bootstrap-pins.h"
SPAWN_DIAGNOSTIC_HEADER = "bsd/kern/b2l-ios27-spawn-diagnostics.h"
DIAG_GATE = """/* TUNABLES runs before userspace. Keep the original early boot query. */
static int b2l_diag_boot_state;

static bool
b2l_diag_boot_requested(void)
{
    int requested = 0;
    PE_parse_boot_argn("b2l_diag", &requested, sizeof(requested));
    return requested == 1;
}

static void
b2l_diag_init(void)
{
    __atomic_store_n(&b2l_diag_boot_state, b2l_diag_boot_requested() ? 1 : -1, __ATOMIC_RELAXED);
}
#ifndef B2L_DIAG_HOST_TEST
STARTUP(TUNABLES, STARTUP_RANK_MIDDLE, b2l_diag_init);
#endif

static bool
b2l_diag_enabled(void)
{
    int state = __atomic_load_n(&b2l_diag_boot_state, __ATOMIC_RELAXED);
    return state == 0 ? b2l_diag_boot_requested() : state > 0;
}

"""
SOFTWARE_EDR_INPUTS = {
    BOOTSTRAP_PIN_HEADER: "59176ca36286d67ef47d203a918443b7f32ce06831da789c267314bbc6ab3c73",
    "bsd/kern/b2l_diag.c": "0425cf8bd915f243cd66cce94e44ae9c9f8738965d148839e7489e764f0c709a",
    "bsd/kern/kern_exec.c": "321d817dbb6b851f6b9bf71d9c9ca9d41a9a4b30b30c16366eb941415f475acd",
}
SOFTWARE_EDR_PREPARED_SHA256 = {
    BOOTSTRAP_PIN_HEADER: "eba0d710488efba894203d5c530fac60d9ab54ca3baac1dee4e760d21ef4acbc",
    "bsd/kern/b2l_diag.c": "1ea027e8b4a9d81a4a9e660f508b91936682581f46ed8ea079d867412de2939f",
    "bsd/kern/kern_exec.c": "2a00a4444c46ac12d5abde6e67992f8698b6a208c1c890ae88ec42bc583930ea",
    SPAWN_DIAGNOSTIC_HEADER: "4e364cf0286f7b04ff4396cbdf6c836070f2eda1db8b36c078dbe572503defee",
}
# Software-render accelerator stand-in, applied on top of the HFS-prepared
# B2LFramebuffer.cpp (the file as the ufs-read-sync build leaves it).
SOFTWARE_RENDER_INPUT_SHA256 = "a349218b614b337f808ee6f5cc9fa6923e31d954bd0a17fd7614bd8acf6ff17e"
SOFTWARE_RENDER_PREPARED_SHA256 = "02b044ad3e28ebfa35aada94c3b58c4f45b3a6375c124b11ab17df5eb39b2d8d"
SOFTWARE_RENDER_MARKER = b"software accelerator 'sgx' published"
SOFTWARE_RENDER_CLASS = """
/* B2L software-render accelerator stand-in. 24B119 CoreAnimation waits about
 * thirty seconds per process for a graphics-accelerator service to appear
 * before it falls back to its software renderer; with no GPU here that wait
 * otherwise stalls the frontboard main-display layout. Publishing a bare
 * accelerator (named "sgx") ends the wait. Advertising no MetalPluginName /
 * MetalPluginClassName and no OpenGL ES driver, Metal and GLES pass it over and
 * CoreAnimation composites in software onto the CPU framebuffer. It registers
 * no GPU and claims no graphics API. */
class IOAcceleratorES : public IOService {
	OSDeclareDefaultStructors(IOAcceleratorES);
};
OSDefineMetaClassAndStructors(IOAcceleratorES, IOService);
"""
SOFTWARE_RENDER_PUBLISH = """	IOAcceleratorES *accel = OSTypeAlloc(IOAcceleratorES);
	if (accel != NULL) {
		if (accel->init() && accel->attach(provider)) {
			accel->setName("sgx");
			accel->registerService();
			IOLog("B2L FB: software accelerator 'sgx' published (no Metal/GLES)\\n");
		}
		accel->release();
	}
"""


def transform_software_render(source):
    text = profile.source_text(source, SOFTWARE_RENDER_INPUT_SHA256)
    anchor2 = "OSDefineMetaClassAndStructors(IOMobileFramebufferUserClient, IOUserClient);\n"
    text = profile.replace_once(text, anchor2, anchor2 + SOFTWARE_RENDER_CLASS)
    anchor = ('\tregisterService();\n\tIOLog("B2L FB: AppleCLCD %ux%u stride %u at '
              '0x%llx, default surface %u\\n",')
    text = profile.replace_once(text, anchor, SOFTWARE_RENDER_PUBLISH + anchor)
    return text.encode("utf-8")


def software_render_identity(*, linked=False):
    return {"accelerator_service": "sgx", "metal_plugin_advertised": False,
            "original_sha256": SOFTWARE_RENDER_INPUT_SHA256,
            "prepared_sha256": SOFTWARE_RENDER_PREPARED_SHA256,
            "linked_marker_checked": linked}


def transform_lockdown_mode(source):
    text = profile.source_text(source, LOCKDOWN_SOURCE_SHA256)
    anchor = "__startup_func\nvoid\nlockdown_mode_init(void)"
    declaration = """#if defined(ARM64_BOARD_CONFIG_B2L)
/* iOS 27 reads the existing state through a 64-bit sysctl. */
SYSCTL_PROC(_security_mac, OID_AUTO, lockdown_mode_state_public,
    CTLTYPE_QUAD | CTLFLAG_RD | CTLFLAG_LOCKED, &lockdown_mode_state, 0,
    sysctl_handle_int2quad, "Q", "Lockdown Mode state (64-bit)");
#endif

"""
    return profile.replace_once(text, anchor, declaration + anchor).encode("utf-8")


def transform_framebuffer_swap(source):
    text = profile.source_text(source, FRAMEBUFFER_SWAP_ORIGINAL_SHA256)
    size = "#define B2L_FB_SWAP_REC_SIZE          0x588\n"
    text = profile.replace_once(text, size, size + "#define B2L_FB_IOS27_SWAP_REC_SIZE    0x6e0\n")
    old = (
        "\t\tuint8_t rec[B2L_FB_SWAP_REC_SIZE];\n"
        "\t\tif (args->structureInputDescriptor != NULL ||\n"
        "\t\t    args->structureInput == NULL || args->structureInputSize != B2L_FB_SWAP_REC_SIZE) {"
    )
    new = """\t\tuint8_t rec[B2L_FB_SWAP_REC_SIZE];
\t\tconst bool ios27Record = args->structureInputSize == B2L_FB_IOS27_SWAP_REC_SIZE;
\t\tif (ios27Record && (args->scalarInputCount != 0 || args->scalarOutputCount != 0 ||
\t\t    args->structureOutputSize != 0 || args->structureOutputDescriptor != NULL ||
\t\t    args->structureOutputDescriptorSize != 0)) {
\t\t\treturn kIOReturnBadArgument;
\t\t}
\t\t/* 24B119 selector 5 uses the same four-layer CPU scanout fields
\t\t * in a larger in-band record. The blitter only consumes the
\t\t * common fields; retain its existing bounded snapshot. */
\t\tif (args->structureInputDescriptor != NULL || args->structureInput == NULL ||
\t\t    (!ios27Record && args->structureInputSize != B2L_FB_SWAP_REC_SIZE)) {"""
    return profile.replace_once(text, old, new).encode("utf-8")


def framebuffer_swap_identity():
    return {"original_sha256": FRAMEBUFFER_SWAP_ORIGINAL_SHA256,
            "prepared_sha256": FRAMEBUFFER_SWAP_ADAPTED_SHA256,
            "selector": 5, "old_record_bytes": 0x588, "ios27_record_bytes": 0x6e0}


def transform_hfs_attribute_source(relative, source):
    digest, edits = HFS_ATTRIBUTE_EDITS[relative]
    text = profile.source_text(source, digest)
    for old, new in edits:
        text = profile.replace_once(text, old, new)
    return text.encode("utf-8")


def hfs_attributes_identity(*, linked=False):
    return {"extended_volume_attribute_bits": 0x50,
            "prepared_files": HFS_ATTRIBUTE_PREPARED_SHA256.copy(),
             "linked_startup_markers_checked": linked}


def transform_software_edr_source(relative, source):
    text = profile.source_text(source, SOFTWARE_EDR_INPUTS[relative])
    if relative == BOOTSTRAP_PIN_HEADER:
        return profile.replace_once(text, profile.digest_array(profile.CACHE_SHA256),
                                    profile.digest_array(SOFTWARE_EDR_CACHE_SHA256)).encode()
    if relative == "bsd/kern/b2l_diag.c":
        anchor = '    int requested=0;PE_parse_boot_argn("b2l_diag",&requested,sizeof(requested));'
        text = profile.replace_once(text, "#include <kern/clock.h>\n",
                                    "#include <kern/clock.h>\n#include <kern/startup.h>\n")
        text = profile.replace_once(text, anchor + "\n    return requested==1?r:-1;",
                                    "    return b2l_diag_enabled()?r:-1;")
        profile.check(text.count(anchor + "\n    if(requested!=1)return;") == 2,
                      "diagnostic_boot_gate_anchor_mismatch")
        text = text.replace(anchor + "\n    if(requested!=1)return;", "    if(!b2l_diag_enabled())return;")
        text = profile.replace_once(text, anchor + "if(requested!=1)return;", "    if(!b2l_diag_enabled())return;")
        return profile.replace_once(text, "static int progress_role(void)\n",
                                    DIAG_GATE + "static int progress_role(void)\n").encode()

    start = "\nint\nposix_spawn(proc_t ap,"
    stop = "\n/*\n * proc_exec_switch_task\n"
    profile.check(text.count(start) == text.count(stop) == 1, "spawn_diagnostic_boundary_mismatch")
    prefix, region = text.split(start)
    spawn, suffix = region.split(stop)
    spawn = profile.replace_once(spawn, "\t} *__spawn_data;\n", """\t} *__spawn_data;
#if defined(ARM64_BOARD_CONFIG_B2L)
\tconst struct b2l_ios27_spawn_sample probe = b2l_ios27_spawn_begin(uap->path);
\tbool image_attempted = false;
#endif
""")
    spawn = profile.replace_once(spawn, "\terror = exec_activate_image(imgp);\n",
                                 "#if defined(ARM64_BOARD_CONFIG_B2L)\n\timage_attempted = true;\n#endif\n"
                                 "\terror = exec_activate_image(imgp);\n")
    spawn = profile.replace_once(spawn, "\tassert(spawn_no_exec || exec_failure_reason == NULL);\n",
                                 "\tassert(spawn_no_exec || exec_failure_reason == NULL);\n"
                                 "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
                                 "\tb2l_ios27_spawn_end(probe, error, image_attempted, exec_done);\n"
                                 "#endif\n")
    prefix = profile.replace_once(prefix, "#include <pexpert/device_tree.h>\n",
                                  '#include <pexpert/device_tree.h>\n'
                                  '#if defined(ARM64_BOARD_CONFIG_B2L)\n#include <mach/mach_time.h>\n'
                                  '#include "b2l-ios27-spawn-diagnostics.h"\n#endif\n')
    return (prefix + start + spawn + stop + suffix).encode()


def software_edr_identity(*, linked=False):
    return {"cache_sha256": SOFTWARE_EDR_CACHE_SHA256, "prepared_files": SOFTWARE_EDR_PREPARED_SHA256.copy(),
            "linked_cache_pin_and_spawn_markers_checked": linked}


class RootExperiment(parent.SpawnExperiment):
    def __init__(self, output):
        super().__init__(output)
        self.report.update(profile=profile.PROFILE, geometry_only=False,
                           ios27_userspace="PREINSTALLED_LOCAL_ROOT_REQUIRED_NOT_UPLOADED",
                           readonly_diagnostic_bootstrap=True)

    def prepare_sources(self, sources):
        self.report["phase"] = "compile_matched_diagnostic"
        self.save()
        compiled = diagnostic.collect(self.output / "diagnostic")
        self.report["diagnostic"] = compiled
        if compiled.get("status") != "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED":
            raise base.ProbeError("root_diagnostic_build_failed")
        # Preserve the parent's real source preparation, both geometry macro
        # controls and fatal native guarded-spawn tests; do not prepare twice.
        original = super().prepare_sources(sources)
        try:
            receipt = profile.adapt_prepared(self.output / "prepared", original,
                self.output / "diagnostic/b2l-ios27-runtime-diagnostic", compiled["loading_contract"]["sha256"])
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        self.report["root_bootstrap"] = receipt["root_bootstrap"]
        return receipt


class PublicLockdownExperiment(RootExperiment):
    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        helper = receipt["root_bootstrap"]["helper"]
        if helper["bytes"] != INSTALLED_HELPER_BYTES or helper["sha256"] != INSTALLED_HELPER_SHA256:
            raise base.ProbeError("installed_helper_identity_mismatch")
        prepared = self.output / "prepared"
        relative = "bsd/kern/lockdown_mode.c"
        source = prepared / "xnu" / relative
        if not source.is_file() or source.resolve() != source:
            raise base.ProbeError("lockdown_source_file_refused")
        try:
            updated = transform_lockdown_mode(source.read_bytes())
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        receipt["status"] = "ADAPTING_PUBLIC_LOCKDOWN_STATE"
        profile.base.write_receipt(prepared, receipt)
        source.write_bytes(updated)
        if source.read_bytes() != updated:
            raise base.ProbeError("lockdown_source_write_mismatch")
        digest = hashlib.sha256(updated).hexdigest()
        receipt["profile_files"][relative] = digest
        receipt["public_lockdown_state"] = {"original_sha256": LOCKDOWN_SOURCE_SHA256, "prepared_sha256": digest}
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["public_lockdown_state"] = receipt["public_lockdown_state"]
        return receipt

    def compile(self, preflight):
        super().compile(preflight)
        self.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", phase="public_lockdown_oid_inspect")
        kernel = self.output / self.report["kernel_candidate"]["path"]
        data = kernel.read_bytes()
        for name in (b"lockdown_mode_state", b"lockdown_mode_state_public"):
            if b"\0_sysctl__security_mac_" + name + b"\0" not in data:
                raise base.ProbeError("linked_lockdown_oid_missing")
        self.report["public_lockdown_state"]["linked_oids_checked"] = True
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"


class FramebufferSwapExperiment(PublicLockdownExperiment):
    def checkout(self, name):
        if name != "bearssl":
            return super().checkout(name)
        # The runner's upstream RPC failed twice. This mirror's pinned
        # commit and complete tree matched the official fetch byte for byte.
        source = super().checkout(name, source_url=FRAMEBUFFER_BEARSSL_MIRROR)
        self.report["bearssl_source_url"] = FRAMEBUFFER_BEARSSL_MIRROR
        return source

    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        source = prepared / "xnu" / FRAMEBUFFER_SWAP_PATH
        if not source.is_file() or source.resolve() != source:
            raise base.ProbeError("framebuffer_swap_source_file_refused")
        try:
            updated = transform_framebuffer_swap(source.read_bytes())
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        digest = hashlib.sha256(updated).hexdigest()
        if digest != FRAMEBUFFER_SWAP_ADAPTED_SHA256:
            raise base.ProbeError("framebuffer_swap_host_identity_mismatch")
        receipt["status"] = "ADAPTING_FRAMEBUFFER_SWAP"
        profile.base.write_receipt(prepared, receipt)
        source.write_bytes(updated)
        if source.read_bytes() != updated:
            raise base.ProbeError("framebuffer_swap_source_write_mismatch")
        receipt["profile_files"][FRAMEBUFFER_SWAP_PATH] = digest
        receipt["framebuffer_swap"] = framebuffer_swap_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["framebuffer_swap"] = receipt["framebuffer_swap"]
        return receipt


class HfsAttributesExperiment(FramebufferSwapExperiment):
    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        updates = {}
        for relative, expected in HFS_ATTRIBUTE_PREPARED_SHA256.items():
            path = prepared / "xnu" / relative
            if not path.is_file() or path.resolve() != path:
                raise base.ProbeError("hfs_attributes_source_file_refused")
            try:
                updated = transform_hfs_attribute_source(relative, path.read_bytes())
            except profile.RootProfileError as error:
                raise base.ProbeError(str(error)) from None
            if hashlib.sha256(updated).hexdigest() != expected:
                raise base.ProbeError("hfs_attributes_host_identity_mismatch")
            updates[path] = updated

        receipt["status"] = "ADAPTING_IOS27_HFS_ATTRIBUTES"
        profile.base.write_receipt(prepared, receipt)
        for path, updated in updates.items():
            path.write_bytes(updated)
            if path.read_bytes() != updated:
                raise base.ProbeError("hfs_attributes_source_write_mismatch")
        receipt["profile_files"].update(HFS_ATTRIBUTE_PREPARED_SHA256)
        receipt["hfs_attributes"] = hfs_attributes_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["hfs_attributes"] = receipt["hfs_attributes"]
        return receipt

    def compile(self, preflight):
        super().compile(preflight)
        self.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", phase="hfs_startup_marker_inspect")
        data = (self.output / self.report["kernel_candidate"]["path"]).read_bytes()
        if not all(b"B2L IOS27 STARTUP: phase=" + phase in data for phase in (b"before_init ", b"scanout ")):
            raise base.ProbeError("linked_hfs_startup_marker_missing")
        self.report["hfs_attributes"] = hfs_attributes_identity(linked=True)
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"


class SoftwareEdrExperiment(HfsAttributesExperiment):
    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        kernel = prepared / "xnu"
        try:
            updates = {}
            for name in SOFTWARE_EDR_INPUTS:
                path = kernel / name
                profile.check(path.is_file() and path.resolve() == path, "software_edr_source_file_refused")
                updates[name] = transform_software_edr_source(name, path.read_bytes())
            target = kernel / SPAWN_DIAGNOSTIC_HEADER
            profile.check(not target.exists() and not target.is_symlink(), "spawn_diagnostic_header_exists")
            updates[SPAWN_DIAGNOSTIC_HEADER] = (ROOT / "scripts" / target.name).read_bytes()
            profile.check({name: hashlib.sha256(data).hexdigest() for name, data in updates.items()}
                          == SOFTWARE_EDR_PREPARED_SHA256, "software_edr_host_identity_mismatch")
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None

        receipt["status"] = "ADAPTING_IOS27_SOFTWARE_EDR"
        profile.base.write_receipt(prepared, receipt)
        for name, data in updates.items():
            path = kernel / name
            with path.open("xb" if name == SPAWN_DIAGNOSTIC_HEADER else "wb") as target:
                target.write(data)
            if path.read_bytes() != data:
                raise base.ProbeError("software_edr_source_write_mismatch")
        receipt["profile_files"].update(SOFTWARE_EDR_PREPARED_SHA256)
        receipt["root_bootstrap"]["cache_sha256"] = SOFTWARE_EDR_CACHE_SHA256
        receipt["software_edr"] = software_edr_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["software_edr"] = receipt["software_edr"]
        return receipt

    def compile(self, preflight):
        super().compile(preflight)
        self.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", phase="software_edr_linked_inspect")
        data = (self.output / self.report["kernel_candidate"]["path"]).read_bytes()
        if (bytes.fromhex(SOFTWARE_EDR_CACHE_SHA256) not in data or bytes.fromhex(profile.CACHE_SHA256) in data
                or not all(b"B2L IOS27 SPAWN: phase=" + phase in data for phase in (b"entry ", b"return "))):
            raise base.ProbeError("software_edr_linked_cache_pin_or_spawn_markers_refused")
        self.report["software_edr"] = software_edr_identity(linked=True)
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"


def ufs_read_sync_identity():
    return {"original_sha256": ufs.SOURCE_SHA256, "prepared_sha256": ufs.PREPARED_SHA256}


class UfsReadSyncExperiment(SoftwareEdrExperiment):
    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        relative = "bsd/dev/" + ufs.SOURCE_NAME
        path = prepared / "xnu" / relative
        if not path.is_file() or path.resolve() != path:
            raise base.ProbeError("ufs_transport_source_file_refused")
        try:
            updated = ufs.adapt(path.read_bytes())
        except ValueError as error:
            raise base.ProbeError(str(error)) from None
        receipt["status"] = "ADAPTING_IOS27_UFS_READ_SYNC"
        profile.base.write_receipt(prepared, receipt)
        path.write_bytes(updated)
        if hashlib.sha256(path.read_bytes()).hexdigest() != ufs.PREPARED_SHA256:
            raise base.ProbeError("ufs_transport_source_write_mismatch")
        receipt["profile_files"][relative] = ufs.PREPARED_SHA256
        receipt["ufs_read_sync"] = ufs_read_sync_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["ufs_read_sync"] = receipt["ufs_read_sync"]
        return receipt


class SoftwareRenderExperiment(UfsReadSyncExperiment):
    """Add the software-render accelerator stand-in on top of the full chain."""

    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        source = prepared / "xnu" / FRAMEBUFFER_SWAP_PATH
        if not source.is_file() or source.resolve() != source:
            raise base.ProbeError("software_render_source_file_refused")
        try:
            updated = transform_software_render(source.read_bytes())
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        digest = hashlib.sha256(updated).hexdigest()
        if digest != SOFTWARE_RENDER_PREPARED_SHA256:
            raise base.ProbeError("software_render_host_identity_mismatch")
        receipt["status"] = "ADAPTING_IOS27_SOFTWARE_RENDER"
        profile.base.write_receipt(prepared, receipt)
        source.write_bytes(updated)
        if source.read_bytes() != updated:
            raise base.ProbeError("software_render_source_write_mismatch")
        receipt["profile_files"][FRAMEBUFFER_SWAP_PATH] = digest
        receipt["software_render"] = software_render_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["software_render"] = receipt["software_render"]
        return receipt

    def compile(self, preflight):
        super().compile(preflight)
        self.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", phase="software_render_linked_inspect")
        data = (self.output / self.report["kernel_candidate"]["path"]).read_bytes()
        if SOFTWARE_RENDER_MARKER not in data:
            raise base.ProbeError("software_render_linked_marker_missing")
        self.report["software_render"] = software_render_identity(linked=True)
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"


def experiment_for(*, public_lockdown_state=False, ios27_swap_record=False, ios27_hfs_attributes=False,
                   ios27_software_edr=False, ios27_ufs_read_sync=False, ios27_software_render=False):
    if ios27_software_render:
        return SoftwareRenderExperiment
    if ios27_ufs_read_sync:
        return UfsReadSyncExperiment
    if ios27_software_edr:
        return SoftwareEdrExperiment
    if ios27_hfs_attributes:
        return HfsAttributesExperiment
    if ios27_swap_record:
        return FramebufferSwapExperiment
    return PublicLockdownExperiment if public_lockdown_state else RootExperiment


def main(argv=None):
    parser = base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--public-lockdown-state", action="store_true")
    parser.add_argument("--ios27-swap-record", action="store_true")
    parser.add_argument("--ios27-hfs-attributes", action="store_true")
    parser.add_argument("--ios27-software-edr", action="store_true")
    parser.add_argument("--ios27-ufs-read-sync", action="store_true")
    parser.add_argument("--ios27-software-render", action="store_true")
    try:
        args = parser.parse_args(argv)
        experiment = experiment_for(public_lockdown_state=args.public_lockdown_state,
                                    ios27_swap_record=args.ios27_swap_record,
                                    ios27_hfs_attributes=args.ios27_hfs_attributes,
                                    ios27_software_edr=args.ios27_software_edr,
                                    ios27_ufs_read_sync=args.ios27_ufs_read_sync,
                                    ios27_software_render=args.ios27_software_render)
        report = base.collect(args.output, experiment)
    except (base.ProbeError, OSError, ValueError):
        report = {"status": "FAILED", "error": "root_build_refused", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
