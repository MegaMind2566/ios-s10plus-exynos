package org.ucm.bridge.mcp

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.Build
import android.os.IBinder
import org.ucm.bridge.permissions.PermissionStore
import org.ucm.bridge.security.SecretStore

/**
 * Foreground service that keeps the outbound link alive while the device is
 * online. Event-driven: the link idles until the relay pushes a tool.invoke.
 * If there is no pairing token / relay URL, the service stops itself (nothing
 * runs before the user has paired).
 */
class DeviceLinkService : Service() {

    private var client: DeviceLinkClient? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForegroundCompat()
        val secrets = SecretStore(this)
        val token = secrets.pairingToken
        val relay = secrets.relayBaseUrl
        if (token.isNullOrBlank() || relay.isNullOrBlank()) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (client == null) {
            val router = RequestRouter(applicationContext, PermissionStore(applicationContext))
            client = DeviceLinkClient(relay, token, router).also { it.start() }
        }
        return START_STICKY
    }

    override fun onDestroy() {
        client?.stop()
        client = null
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun startForegroundCompat() {
        val channelId = "ucm_link"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            nm.createNotificationChannel(
                NotificationChannel(channelId, "Connector link", NotificationManager.IMPORTANCE_MIN)
            )
        }
        val notif: Notification = Notification.Builder(this, channelId)
            .setContentTitle("Connector active")
            .setContentText("Linked to your assistant when online")
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .build()
        startForeground(1, notif)
    }
}
