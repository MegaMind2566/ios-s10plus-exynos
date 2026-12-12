# ADAPTERS.md — Sistema di adattatori e matrice onesta

Un adattatore mappa una o più **superfici Android sanzionate** in capability
esposte via MCP. Ogni adattatore **dichiara**: app supportate, versioni,
capability, permessi richiesti, metodi di accesso, limitazioni, operazioni
consentite, stato.

> Non esiste un adattatore "universale" che legge qualsiasi app. Vedi
> `FEASIBILITY.md` §0.2. Gli adattatori specifici sono per lo più **preset** di
> deep-link/filtri sopra gli adattatori generici.

## Adattatori generici (il vero motore)
| Adattatore | Superficie | Capability reali | Permesso |
|---|---|---|---|
| NotificationsAdapter | `NotificationListenerService` | leggere notifiche in arrivo (filtrate) | accesso speciale |
| CalendarAdapter | `CalendarContract` | leggere/creare/modificare eventi | `READ/WRITE_CALENDAR` |
| ContactsAdapter | `ContactsContract` | cercare contatti | `READ_CONTACTS` |
| DocumentsAdapter | SAF | leggere documenti scelti | selezione utente |
| IntentAdapter | Intent/deep link | aprire app, precompilare, condividere | nessuno |
| ShareAdapter | `ACTION_SEND` | ricevere/inviare contenuti (con tap) | nessuno |
| AppFunctionsAdapter | AppFunctions (Android 16+) | chiamare funzioni esposte dall'app | dipende |

## Adattatori specifici (preset) — matrice onesta
Legenda: ✅ reale · 🔔 solo livello notifica · ↗️ solo via Intent (tap utente) ·
☁️ solo via API cloud ufficiale + OAuth (modulo opzionale) · ❌ non disponibile

| App | Leggi contenuti/storico | Notifiche | Invia/bozza | Note |
|---|---|---|---|---|
| WhatsApp | ❌ | 🔔 | ↗️ | nessuna API on-device; invio via Intent con tap |
| Telegram | ❌ (app) / ☁️ (Bot/MTProto separato) | 🔔 | ↗️ / ☁️ | API = client separato con credenziali utente |
| Signal/Messenger | ❌ | 🔔 | ↗️ | |
| Gmail | ☁️ (Gmail API) | 🔔 | ☁️ / ↗️ | modulo OAuth opzionale |
| Outlook / M365 | ☁️ (Graph) | 🔔 | ☁️ / ↗️ | modulo OAuth opzionale |
| Google Calendar | ✅ (Provider) | 🔔 | ✅ | via CalendarContract |
| Samsung Calendar | ✅ (Provider) | 🔔 | ✅ | via CalendarContract |
| Google Drive | ↗️/SAF (locale) ☁️ (API) | 🔔 | ↗️/☁️ | |
| OneDrive | SAF (locale) ☁️ (Graph) | 🔔 | ↗️/☁️ | |
| Contatti di sistema | ✅ | — | — | via ContactsContract |

## Interfaccia adattatore (contratto)
```kotlin
interface Adapter {
    val id: String
    val supportedPackages: List<String>     // vuoto = generico
    fun declaredCapabilities(ctx: DeviceContext): List<Capability>
    fun requiredPermissions(cap: Capability): List<AndroidPermission>
    fun limitations(): List<String>
    fun status(ctx: DeviceContext): AdapterStatus
    suspend fun execute(op: AuthorizedOperation): OperationResult // solo se autorizzata
}
```

## Fallback
Se un'app non ha adattatore dedicato, si usano le capability **generiche**
ufficialmente consentite (notifiche filtrate, Intent, SAF). Mai root o bypass.
Leggere le notifiche **non** implica accesso allo storico completo dell'app.
