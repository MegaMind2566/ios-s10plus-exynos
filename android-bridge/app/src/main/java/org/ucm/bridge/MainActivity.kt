package org.ucm.bridge

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * Entry screen. The real UI has the sections listed in README (Home, Apps, AI
 * Connections, Permissions, Organization, Preferences, Automations, Reports,
 * Memory, Privacy, Diagnostics, Settings, Backup). This file shows the skeleton
 * and the single most important screen: the app list where every app starts
 * DISABLED and the user enables access explicitly.
 */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { AppListScreen() } }
    }
}

private data class UiApp(val label: String, val packageId: String, var enabled: Boolean)

@Composable
private fun AppListScreen() {
    // Placeholder data; wired to AppDiscovery + PermissionStore in the full build.
    val apps = remember {
        mutableStateOf(
            listOf(
                UiApp("Calendar", "com.google.android.calendar", false),
                UiApp("Contacts", "android.contacts", false),
                UiApp("Messaging", "com.whatsapp", false),
            )
        )
    }
    Scaffold(topBar = { TopAppBar(title = { Text("Apps — all disabled by default") }) }) { pad ->
        LazyColumn(Modifier.padding(pad)) {
            items(apps.value) { app -> AppRow(app) }
        }
    }
}

@Composable
private fun AppRow(app: UiApp) {
    var checked by remember { mutableStateOf(app.enabled) }
    Column(Modifier.padding(16.dp)) {
        Text(app.label, style = MaterialTheme.typography.titleMedium)
        Text(app.packageId, style = MaterialTheme.typography.bodySmall)
        Switch(checked = checked, onCheckedChange = { checked = it /* persist via PermissionStore */ })
    }
}
