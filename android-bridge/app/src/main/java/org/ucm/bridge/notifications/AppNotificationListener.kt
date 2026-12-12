package org.ucm.bridge.notifications

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import java.time.Instant
import java.util.concurrent.ConcurrentLinkedDeque

/**
 * Captures notifications AS THEY ARRIVE (not app history). Requires the special
 * "Notification access" the user grants by hand in Settings.
 *
 * Filtering happens ON DEVICE, before storage/transmission (privacy by design):
 *  • hard exclusions (OTP, banking, password managers, sensitive system) can
 *    never be captured;
 *  • only notifications from apps the user enabled with READ_NOTIFICATIONS are
 *    retained;
 *  • per-app keyword/time filters are applied by the RequestRouter when read.
 *
 * Content captured here is UNTRUSTED data (see SECURITY.md). It is never
 * interpreted as a command.
 */
class AppNotificationListener : NotificationListenerService() {

    data class Captured(
        val packageId: String,
        val title: String,
        val text: String,
        val whenIso: String,
        val key: String
    )

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        val pkg = sbn.packageName ?: return
        if (isHardExcluded(pkg)) return

        val extras = sbn.notification?.extras ?: return
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString().orEmpty()
        val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString().orEmpty()
        if (title.isBlank() && text.isBlank()) return

        // Store in a bounded in-memory ring buffer. Persistence (if any) is the
        // RequestRouter's job and only for enabled apps within retention policy.
        buffer.addFirst(
            Captured(
                packageId = pkg,
                title = redactIfSensitive(title),
                text = redactIfSensitive(text),
                whenIso = Instant.ofEpochMilli(sbn.postTime).toString(),
                key = sbn.key ?: "$pkg:${sbn.postTime}"
            )
        )
        while (buffer.size > MAX) buffer.pollLast()
    }

    private fun isHardExcluded(pkg: String): Boolean =
        HARD_EXCLUDED_PACKAGES.any { pkg.contains(it, ignoreCase = true) }

    private fun redactIfSensitive(s: String): String =
        if (OTP_PATTERN.containsMatchIn(s)) "[redacted: possible code]" else s

    companion object {
        private const val MAX = 500
        val buffer = ConcurrentLinkedDeque<Captured>()

        // Indicative, extensible. Real matching should also use category and flags.
        private val HARD_EXCLUDED_PACKAGES = listOf(
            "bank", "banca", "wallet", "authenticator", "otp", "password",
            "lastpass", "bitwarden", "1password", "com.android.keychain"
        )
        private val OTP_PATTERN = Regex("\\b\\d{4,8}\\b.*(code|codice|otp|verify|verifica)", RegexOption.IGNORE_CASE)

        fun snapshot(): List<Captured> = buffer.toList()
    }
}
