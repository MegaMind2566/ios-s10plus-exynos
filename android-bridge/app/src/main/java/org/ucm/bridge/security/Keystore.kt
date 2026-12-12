package org.ucm.bridge.security

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

/**
 * Stores the pairing token and other secrets using the Android Keystore-backed
 * EncryptedSharedPreferences. Secrets are never written to source, logs, or sent
 * to the AI client. The pairing token is revocable (delete + re-pair).
 */
class SecretStore(context: Context) {

    private val prefs by lazy {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        EncryptedSharedPreferences.create(
            context,
            "ucm_secrets",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    }

    var pairingToken: String?
        get() = prefs.getString(KEY_TOKEN, null)
        set(value) = prefs.edit().apply {
            if (value == null) remove(KEY_TOKEN) else putString(KEY_TOKEN, value)
        }.apply()

    var relayBaseUrl: String?
        get() = prefs.getString(KEY_RELAY, null)
        set(value) = prefs.edit().putString(KEY_RELAY, value).apply()

    fun clearAll() = prefs.edit().clear().apply()

    private companion object {
        const val KEY_TOKEN = "pairing_token"
        const val KEY_RELAY = "relay_base_url"
    }
}
