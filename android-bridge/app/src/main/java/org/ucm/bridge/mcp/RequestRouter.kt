package org.ucm.bridge.mcp

import android.content.Context
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.ucm.bridge.model.AutonomyLevel
import org.ucm.bridge.model.Capability
import org.ucm.bridge.notifications.AppNotificationListener
import org.ucm.bridge.permissions.PermissionStore
import java.time.Instant

/**
 * Receives a relayed tool.invoke, performs the AUTHORITATIVE on-device
 * authorization check, runs the matching adapter, and returns an already
 * filtered result. Never executes arbitrary commands. State-changing
 * operations are only *prepared*; actual send/create needs explicit user
 * confirmation in the app UI (not modelled here).
 */
class RequestRouter(
    private val context: Context,
    private val permissions: PermissionStore,
) {
    private val json = Json { ignoreUnknownKeys = true }

    // tool -> (capability, minimum autonomy, target package or null)
    private data class Spec(val cap: Capability, val level: AutonomyLevel, val pkgArg: String?)

    private val specs: Map<String, Spec> = mapOf(
        "get_notifications" to Spec(Capability.READ_NOTIFICATIONS, AutonomyLevel.CONSULT, "packageId"),
        "search_notifications" to Spec(Capability.READ_NOTIFICATIONS, AutonomyLevel.CONSULT, "packageId"),
        "get_calendar_events" to Spec(Capability.READ_CALENDAR, AutonomyLevel.CONSULT, null),
        "search_calendar_events" to Spec(Capability.READ_CALENDAR, AutonomyLevel.CONSULT, null),
        "check_calendar_conflicts" to Spec(Capability.READ_CALENDAR, AutonomyLevel.CONSULT, null),
        "prepare_calendar_event" to Spec(Capability.CREATE_EVENT, AutonomyLevel.ASSIST, null),
        "search_contacts" to Spec(Capability.READ_CONTACTS, AutonomyLevel.CONSULT, null),
        "search_documents" to Spec(Capability.READ_SELECTED_DOCUMENTS, AutonomyLevel.CONSULT, null),
        "prepare_reply" to Spec(Capability.PREPARE_REPLY, AutonomyLevel.ASSIST, "packageId"),
        "prepare_email_draft" to Spec(Capability.CREATE_DRAFT, AutonomyLevel.ASSIST, null),
    )

    suspend fun invoke(name: String, args: JsonObject): JsonObject {
        // Pure status/config tools need no app authorization (they expose only
        // non-sensitive connector state); omitted here for brevity.
        val spec = specs[name] ?: return unavailable(
            source = "router",
            reason = "tool '$name' not available on this device or not implemented"
        )

        val pkg = spec.pkgArg?.let { (args[it] as? JsonPrimitive)?.content }
            ?: defaultPackageFor(spec.cap)
        val globalAutonomy = AutonomyLevel.CONSULT // TODO: read from config store

        val granted = permissions.authorize(pkg, spec.cap, spec.level, globalAutonomy)
            ?: return notAuthorized(pkg, spec.cap)

        return when (name) {
            "get_notifications", "search_notifications" -> readNotifications(pkg, args, name)
            "get_calendar_events", "search_calendar_events", "check_calendar_conflicts" ->
                // Real implementation reads CalendarContract; shown as a stub that
                // declares its source honestly. See TEST_REPORT.md for status.
                stubRead("CalendarContract", "calendar read not yet implemented on device")
            "prepare_calendar_event", "prepare_reply", "prepare_email_draft" ->
                prepareOnly(name, args)
            "search_contacts" -> stubRead("ContactsContract", "contacts read not yet implemented")
            "search_documents" -> stubRead("SAF", "document search not yet implemented")
            else -> unavailable("router", "unhandled tool")
        }.also { _ -> granted /* granted set available for finer per-field filtering */ }
    }

    // ---- real adapter: notifications (filtered on-device) ----
    private fun readNotifications(pkg: String?, args: JsonObject, name: String): JsonObject {
        val query = (args["query"] as? JsonPrimitive)?.content?.lowercase()
        val items = AppNotificationListener.snapshot()
            .asSequence()
            .filter { pkg == null || it.packageId == pkg }
            .filter { name != "search_notifications" || query == null ||
                it.title.lowercase().contains(query) || it.text.lowercase().contains(query) }
            .take(25)
            .map {
                buildJsonObject {
                    put("packageId", JsonPrimitive(it.packageId))
                    put("title", JsonPrimitive(it.title))
                    put("text", JsonPrimitive(it.text))
                    put("when", JsonPrimitive(it.whenIso))
                }
            }
            .toList()
        return buildJsonObject {
            put("ok", JsonPrimitive(true))
            put("source", JsonPrimitive("NotificationListener"))
            put("updatedAt", JsonPrimitive(Instant.now().toString()))
            put("note", JsonPrimitive("Notification-level only, not app history."))
            put("items", json.parseToJsonElement(json.encodeToString(
                kotlinx.serialization.builtins.ListSerializer(JsonObject.serializer()), items)))
        }
    }

    private fun prepareOnly(name: String, args: JsonObject): JsonObject = buildJsonObject {
        put("ok", JsonPrimitive(true))
        put("source", JsonPrimitive("draft"))
        put("updatedAt", JsonPrimitive(Instant.now().toString()))
        put("status", JsonPrimitive("prepared"))
        put("requiresUserConfirmation", JsonPrimitive(true))
        put("tool", JsonPrimitive(name))
        put("draft", args)
    }

    private fun stubRead(source: String, reason: String) = buildJsonObject {
        put("ok", JsonPrimitive(false))
        put("source", JsonPrimitive(source))
        put("updatedAt", JsonPrimitive(Instant.now().toString()))
        put("incomplete", JsonPrimitive(true))
        put("unavailableReason", JsonPrimitive(reason))
    }

    private fun notAuthorized(pkg: String?, cap: Capability) = buildJsonObject {
        put("ok", JsonPrimitive(false))
        put("source", JsonPrimitive("authorization"))
        put("updatedAt", JsonPrimitive(Instant.now().toString()))
        put("unavailableReason", JsonPrimitive(
            "not_authorized: app='${pkg ?: "?"}' lacks capability ${cap.name} or sufficient autonomy"))
    }

    private fun unavailable(source: String, reason: String) = buildJsonObject {
        put("ok", JsonPrimitive(false))
        put("source", JsonPrimitive(source))
        put("updatedAt", JsonPrimitive(Instant.now().toString()))
        put("unavailableReason", JsonPrimitive(reason))
    }

    private fun defaultPackageFor(cap: Capability): String? = when (cap) {
        Capability.READ_CALENDAR -> "android.calendar"
        Capability.READ_CONTACTS -> "android.contacts"
        Capability.READ_SELECTED_DOCUMENTS -> "android.documents"
        else -> null
    }
}
