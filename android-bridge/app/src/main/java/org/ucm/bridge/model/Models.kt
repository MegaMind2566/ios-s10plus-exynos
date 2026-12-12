package org.ucm.bridge.model

import kotlinx.serialization.Serializable

/** Autonomy levels — mirror CONFIGURATION.md. The most restrictive wins. */
enum class AutonomyLevel(val level: Int) {
    DISABLED(0), CONSULT(1), ASSIST(2), CONTROLLED(3), AUTOMATED(4);
    companion object {
        fun of(n: Int) = entries.firstOrNull { it.level == n } ?: DISABLED
    }
}

/** Granular capabilities, enabled independently per app. */
enum class Capability {
    READ_NOTIFICATIONS, READ_CONTENT, READ_METADATA, READ_HISTORY, SEARCH,
    READ_ATTACHMENTS, READ_SELECTED_DOCUMENTS, READ_CONTACTS, READ_CALENDAR,
    PREPARE_REPLY, CREATE_DRAFT, CREATE_EVENT, CREATE_REMINDER, OPEN_APP,
    EXECUTE_ACTION
}

enum class AccessMode { TEMPORARY, REVOCABLE, SUSPENDED, REVOKED }

@Serializable
data class TimeWindow(val startMinute: Int, val endMinute: Int) // minutes from midnight

@Serializable
data class AppFilters(
    val keywords: List<String> = emptyList(),
    val excludedKeywords: List<String> = emptyList(),
    val contacts: List<String> = emptyList(),
    val timeWindows: List<TimeWindow> = emptyList(),
    val periodFromIso: String? = null,
    val periodToIso: String? = null
)

@Serializable
data class AppAuthorization(
    val packageId: String,
    val enabled: Boolean = false,          // every app starts disabled
    val autonomy: Int = 0,
    val capabilities: Set<String> = emptySet(),
    val filters: AppFilters = AppFilters(),
    val accessMode: AccessMode = AccessMode.REVOCABLE,
    val expiresAtIso: String? = null       // for TEMPORARY
)

@Serializable
data class DiscoveredApp(
    val packageId: String,
    val label: String,
    val versionName: String?,
    val hasAdapter: Boolean,
    val linked: Boolean
)

/** A tool call that has passed authorization and is ready to execute. */
data class AuthorizedOperation(
    val tool: String,
    val arguments: Map<String, Any?>,
    val app: AppAuthorization?,
    val grantedCapabilities: Set<Capability>
)

/** Standard envelope so every response states provenance and freshness. */
@Serializable
data class OperationResult(
    val ok: Boolean,
    val data: String? = null,              // JSON string of payload
    val source: String,                    // e.g. "CalendarContract", "NotificationListener"
    val updatedAtIso: String,
    val incomplete: Boolean = false,
    val unavailableReason: String? = null
)
