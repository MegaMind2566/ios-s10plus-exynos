// MCP tool catalogue. These are the *contracts* exposed to the AI client.
// The server does NOT execute them: every call is relayed to the device, which
// verifies authorization locally and returns already-filtered data.
//
// The set of tools actually usable is determined dynamically by the device based
// on enabled apps and granted permissions (the device may return
// "not_supported" / "not_authorized"). See README and PERMISSIONS.md.

export interface ToolDef {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>; // JSON Schema
  /** Does invoking this tool change state on the device/outside world? */
  mutating: boolean;
  /** Minimum autonomy level required (0..4). See CONFIGURATION.md. */
  minAutonomy: 0 | 1 | 2 | 3 | 4;
}

const paginated = {
  cursor: { type: "string", description: "Opaque pagination cursor from a previous response." },
  limit: { type: "integer", minimum: 1, maximum: 100, default: 25 },
};

export const TOOLS: ToolDef[] = [
  // ---- status / discovery (read-only) ----
  { name: "get_device_status", description: "Connection state, OS version, battery/network constraints, and which OS limitations are active.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "get_connector_status", description: "Connector health, last sync time, active quotas and whether any feature is suspended.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "list_authorized_apps", description: "Apps the user has explicitly enabled for the assistant, with their granted capabilities.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "get_app_capabilities", description: "Capabilities available for one app, marking unsupported ones honestly.", inputSchema: { type: "object", properties: { packageId: { type: "string" } }, required: ["packageId"] }, mutating: false, minAutonomy: 1 },
  { name: "get_granted_permissions", description: "Granular permissions currently granted, per app.", inputSchema: { type: "object", properties: { packageId: { type: "string" } } }, mutating: false, minAutonomy: 1 },
  { name: "get_data_availability", description: "For a requested data type, says whether it is available, partial, or unavailable and why.", inputSchema: { type: "object", properties: { dataType: { type: "string" }, packageId: { type: "string" } }, required: ["dataType"] }, mutating: false, minAutonomy: 1 },
  { name: "get_available_capabilities", description: "All capabilities currently available on this device given apps + permissions.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },

  // ---- notifications (read-only, filtered on-device) ----
  { name: "get_notifications", description: "Recent authorized notifications (already filtered on-device). Not app history.", inputSchema: { type: "object", properties: { packageId: { type: "string" }, since: { type: "string", description: "ISO-8601" }, ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "search_notifications", description: "Search within authorized, filtered notifications.", inputSchema: { type: "object", properties: { query: { type: "string" }, packageId: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },

  // ---- communications (availability depends on surface; often notification-level) ----
  { name: "get_recent_communications", description: "Recent authorized communications. May be notification-level only depending on the app (see ADAPTERS.md).", inputSchema: { type: "object", properties: { packageId: { type: "string" }, ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "search_communications", description: "Search authorized communications.", inputSchema: { type: "object", properties: { query: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },
  { name: "get_unread_communications", description: "Unread items visible via authorized surfaces.", inputSchema: { type: "object", properties: { ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "get_communication_details", description: "Details of one authorized item by id.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] }, mutating: false, minAutonomy: 1 },

  // ---- email (only via official cloud API module if enabled) ----
  { name: "search_emails", description: "Search emails (requires the optional OAuth email module; otherwise not_supported).", inputSchema: { type: "object", properties: { query: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },
  { name: "get_email_details", description: "Email details by id (optional OAuth email module).", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] }, mutating: false, minAutonomy: 1 },
  { name: "get_authorized_attachments", description: "List/fetch attachments the user authorized.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] }, mutating: false, minAutonomy: 1 },

  // ---- calendar (real via Content Provider) ----
  { name: "get_calendar_events", description: "Authorized calendar events in a range.", inputSchema: { type: "object", properties: { from: { type: "string" }, to: { type: "string" }, ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "search_calendar_events", description: "Search authorized calendar events.", inputSchema: { type: "object", properties: { query: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },
  { name: "check_calendar_conflicts", description: "Check conflicts for a proposed time slot.", inputSchema: { type: "object", properties: { start: { type: "string" }, end: { type: "string" } }, required: ["start", "end"] }, mutating: false, minAutonomy: 1 },
  { name: "prepare_calendar_event", description: "Prepare (NOT create) a calendar event draft for user confirmation.", inputSchema: { type: "object", properties: { title: { type: "string" }, start: { type: "string" }, end: { type: "string" }, notes: { type: "string" } }, required: ["title", "start"] }, mutating: false, minAutonomy: 2 },

  // ---- drafts / preparation (level 2; nothing is sent) ----
  { name: "prepare_reply", description: "Draft a reply for an authorized item. Preparation only; sending needs explicit user confirmation.", inputSchema: { type: "object", properties: { id: { type: "string" }, intent: { type: "string" } }, required: ["id"] }, mutating: false, minAutonomy: 2 },
  { name: "prepare_email_draft", description: "Draft an email. Preparation only.", inputSchema: { type: "object", properties: { to: { type: "array", items: { type: "string" } }, subject: { type: "string" }, body: { type: "string" } }, required: ["body"] }, mutating: false, minAutonomy: 2 },

  // ---- reminders / contacts / documents (read) ----
  { name: "get_reminders", description: "Authorized reminders.", inputSchema: { type: "object", properties: { ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "search_contacts", description: "Search contacts (READ_CONTACTS).", inputSchema: { type: "object", properties: { query: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },
  { name: "search_documents", description: "Search within documents the user authorized via SAF.", inputSchema: { type: "object", properties: { query: { type: "string" }, ...paginated }, required: ["query"] }, mutating: false, minAutonomy: 1 },

  // ---- preferences / categories / rules (config) ----
  { name: "get_user_preferences", description: "Non-sensitive user preferences relevant to the assistant.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "get_categories", description: "User-defined categories.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "create_category", description: "Propose a new category. Becomes permanent only after user confirmation on-device.", inputSchema: { type: "object", properties: { name: { type: "string" }, description: { type: "string" }, color: { type: "string" }, keywords: { type: "array", items: { type: "string" } } }, required: ["name"] }, mutating: true, minAutonomy: 3 },
  { name: "update_category", description: "Propose changes to a category (confirmation required).", inputSchema: { type: "object", properties: { id: { type: "string" }, patch: { type: "object" } }, required: ["id", "patch"] }, mutating: true, minAutonomy: 3 },
  { name: "delete_category", description: "Propose deleting a category (confirmation required). Does not delete app content.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] }, mutating: true, minAutonomy: 3 },
  { name: "get_classification_rules", description: "User classification rules.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "create_classification_rule", description: "Propose a classification rule (confirmation required).", inputSchema: { type: "object", properties: { rule: { type: "object" } }, required: ["rule"] }, mutating: true, minAutonomy: 3 },
  { name: "update_classification_rule", description: "Propose changes to a rule (confirmation required).", inputSchema: { type: "object", properties: { id: { type: "string" }, patch: { type: "object" } }, required: ["id", "patch"] }, mutating: true, minAutonomy: 3 },

  // ---- automations / tasks / logs ----
  { name: "get_automations", description: "User automations and their state.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "prepare_automation", description: "Propose an automation (confirmation required). Declares if it is local/deterministic or AI-dependent.", inputSchema: { type: "object", properties: { spec: { type: "object" } }, required: ["spec"] }, mutating: true, minAutonomy: 3 },
  { name: "get_pending_tasks", description: "Open tasks/deadlines tracked by the connector.", inputSchema: { type: "object", properties: { ...paginated } }, mutating: false, minAutonomy: 1 },
  { name: "get_sync_status", description: "Last sync per source and any incomplete data.", inputSchema: { type: "object", properties: {} }, mutating: false, minAutonomy: 1 },
  { name: "get_activity_log", description: "Local operation log (what the assistant did/read).", inputSchema: { type: "object", properties: { ...paginated } }, mutating: false, minAutonomy: 1 },
];

export const TOOL_BY_NAME = new Map(TOOLS.map((t) => [t.name, t]));
