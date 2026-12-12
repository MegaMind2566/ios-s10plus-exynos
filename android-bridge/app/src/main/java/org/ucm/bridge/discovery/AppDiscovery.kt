package org.ucm.bridge.discovery

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import org.ucm.bridge.model.DiscoveredApp

/**
 * Dynamic discovery of installed apps that Android allows us to see.
 *
 * Honest limits (see FEASIBILITY.md §0.2): on Android 11+ package visibility is
 * restricted. With QUERY_ALL_PACKAGES (sideload) we can enumerate launchable
 * apps; without it we see only what the <queries> manifest block allows. We do
 * NOT auto-grant anything — discovery only lists; every app stays disabled until
 * the user enables it.
 */
class AppDiscovery(private val context: Context) {

    /** Package ids we have a dedicated preset adapter for (indicative, extensible). */
    private val adapterPackages = setOf(
        "com.whatsapp", "org.telegram.messenger", "com.google.android.gm",
        "com.microsoft.office.outlook", "com.google.android.calendar",
        "com.samsung.android.calendar", "com.google.android.apps.docs",
        "com.microsoft.skydrive"
    )

    fun discover(linkedPackages: Set<String>): List<DiscoveredApp> {
        val pm = context.packageManager
        val launcherIntent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        val resolved = pm.queryIntentActivities(launcherIntent, 0)

        return resolved.asSequence()
            .mapNotNull { it.activityInfo?.packageName }
            .distinct()
            .filter { it != context.packageName }
            .map { pkg ->
                val info = runCatching { pm.getPackageInfo(pkg, 0) }.getOrNull()
                val label = runCatching {
                    pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString()
                }.getOrDefault(pkg)
                DiscoveredApp(
                    packageId = pkg,
                    label = label,
                    versionName = info?.versionName,
                    hasAdapter = pkg in adapterPackages,
                    linked = pkg in linkedPackages
                )
            }
            .sortedBy { it.label.lowercase() }
            .toList()
    }

    fun iconOrNull(packageId: String) =
        runCatching { context.packageManager.getApplicationIcon(packageId) }.getOrNull()
}
