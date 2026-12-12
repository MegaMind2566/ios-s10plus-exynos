package org.ucm.bridge.permissions

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.first
import kotlinx.serialization.json.Json
import org.ucm.bridge.model.AppAuthorization
import org.ucm.bridge.model.AutonomyLevel
import org.ucm.bridge.model.Capability
import java.time.Instant

private val Context.dataStore by preferencesDataStore(name = "authorizations")

/**
 * Local source of truth for granular authorizations. The relay server and the
 * AI client can NOT override what is stored here. Every operation is checked
 * against this store on-device before anything is read or done.
 */
class PermissionStore(private val context: Context) {

    private val json = Json { ignoreUnknownKeys = true }
    private val key = stringPreferencesKey("apps")

    suspend fun all(): Map<String, AppAuthorization> {
        val raw = context.dataStore.data.first()[key] ?: return emptyMap()
        return runCatching {
            json.decodeFromString<List<AppAuthorization>>(raw).associateBy { it.packageId }
        }.getOrDefault(emptyMap())
    }

    suspend fun get(packageId: String): AppAuthorization? = all()[packageId]

    suspend fun upsert(auth: AppAuthorization) {
        val map = all().toMutableMap()
        map[auth.packageId] = auth
        persist(map.values.toList())
    }

    /** Revoke immediately and drop associated derived data (caller clears caches). */
    suspend fun revoke(packageId: String) {
        val map = all().toMutableMap()
        map.remove(packageId)
        persist(map.values.toList())
    }

    suspend fun disconnectAll() = persist(emptyList())

    private suspend fun persist(list: List<AppAuthorization>) {
        context.dataStore.edit { it[key] = json.encodeToString(list) }
    }

    /**
     * The authoritative gate. Returns the granted capabilities for an operation,
     * or null if denied. Most-restrictive-wins is applied by requiring BOTH the
     * global rule and the per-app rule to allow the capability/level.
     */
    suspend fun authorize(
        packageId: String?,
        required: Capability,
        requiredLevel: AutonomyLevel,
        globalAutonomy: AutonomyLevel
    ): Set<Capability>? {
        val app = packageId?.let { get(it) } ?: return null
        if (!app.enabled) return null
        if (app.accessMode.name == "SUSPENDED" || app.accessMode.name == "REVOKED") return null
        app.expiresAtIso?.let {
            if (Instant.parse(it).isBefore(Instant.now())) return null
        }
        val effective = minOf(app.autonomy, globalAutonomy.level) // most restrictive wins
        if (effective < requiredLevel.level) return null
        val granted = app.capabilities.mapNotNull { runCatching { Capability.valueOf(it) }.getOrNull() }.toSet()
        if (required !in granted) return null
        return granted
    }
}
