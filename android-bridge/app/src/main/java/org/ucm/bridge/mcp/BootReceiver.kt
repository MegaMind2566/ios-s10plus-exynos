package org.ucm.bridge.mcp

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat
import org.ucm.bridge.security.SecretStore

/** Re-establishes the link after reboot, but only if the user has paired. */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED) return
        val secrets = SecretStore(context)
        if (secrets.pairingToken.isNullOrBlank() || secrets.relayBaseUrl.isNullOrBlank()) return
        ContextCompat.startForegroundService(context, Intent(context, DeviceLinkService::class.java))
    }
}
