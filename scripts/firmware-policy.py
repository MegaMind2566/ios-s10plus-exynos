"""Original source policy for the XNU-only firmware, without file/device access."""


def kernel_only_firmware_policy(dsc, extra_fdf):
    """Omit the Windows factory-OS UFP binary and its launcher, or refuse drift."""
    launcher = "SiliciumPkg/Applications/UFPLoader/UFPLoader.inf"
    factory_app = "SiliciumPkg/Applications/UFP/ufpdevicefw.inf"
    dsc_launcher = f"  {launcher}\n"
    fdf_launcher = f"  INF {launcher}\n"
    fdf_factory_app = f"  INF {factory_app}\n"
    if (dsc.count(dsc_launcher) != 1 or extra_fdf.count(fdf_launcher) != 1
            or extra_fdf.count(fdf_factory_app) != 1):
        raise ValueError("windows_app_anchor_mismatch")
    omitted_launcher = "  # B2L kernel-only: omit Windows UFP launcher\n"
    dsc = dsc.replace(dsc_launcher, omitted_launcher, 1)
    extra_fdf = extra_fdf.replace(fdf_launcher, omitted_launcher, 1).replace(
        fdf_factory_app, "  # B2L kernel-only: omit Windows factory-OS binary\n", 1
    )
    return dsc, extra_fdf
