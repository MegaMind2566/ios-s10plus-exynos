# PROJECT_STATUS.md

Data: 2026-12-12. Distinzione rigorosa tra progettato / implementato / testato /
non supportato, come richiesto dalla specifica (§21).

## Legenda
- 🟢 Implementato (codice reale nel repo)
- 🟡 Scheletro/stub (struttura reale, logica da completare)
- 🔵 Progettato (documentato, non ancora codificato)
- ⛔ Non possibile a costo zero senza root/bypass (dichiarato, non simulato)
- ❌ Non testato (nessun test eseguito; vedi TEST_REPORT.md)

## Server MCP (relay)
| Componente | Stato |
|---|---|
| Protocollo MCP (initialize/tools.list/tools.call) JSON-RPC su HTTP | 🟢 |
| Durable Object per device, separazione utenti | 🟢 |
| Auth via token di pairing (hash) | 🟢 |
| Relay WebSocket verso device + correlazione richieste | 🟢 |
| Rate limiting, timeout | 🟢 |
| Sanitizzazione anti prompt-injection | 🟢 |
| Catalogo strumenti (36 tool) con schemi | 🟢 |
| Deploy su Cloudflare | 🔵 (da fare da te; vedi INSTALL) · ❌ non testato |

## Android Bridge
| Componente | Stato |
|---|---|
| Manifest, Gradle, struttura progetto | 🟢 |
| Modello dati (autorizzazioni, capability, risultati) | 🟢 |
| PermissionStore (fonte di verità, gate autorizzazioni) | 🟢 |
| AppDiscovery (PackageManager) | 🟢 (limiti visibilità Android 11+) |
| NotificationListener con esclusioni e filtro | 🟢 |
| SecretStore (Keystore/EncryptedSharedPreferences) | 🟢 |
| DeviceLinkClient (WebSocket in uscita + reconnect) | 🟢 |
| DeviceLinkService (foreground) + BootReceiver | 🟢 |
| RequestRouter (gate + dispatch adattatori) | 🟡 (notifiche reali; calendario/contatti/documenti stub) |
| Adattatori Calendario/Contatti/SAF (lettura reale Content Provider) | 🟡 |
| UI Compose completa (13 sezioni) | 🟡 (scheletro + schermata App) |
| Wizard di configurazione iniziale | 🔵 |
| Motore automazioni (WorkManager) | 🔵 |
| Report dinamici, Memoria, Backup/ripristino | 🔵 |
| Blocco biometrico | 🔵 |

## Capability per tipo di dato (vedi FEASIBILITY §0.2)
| Dato | Stato |
|---|---|
| Notifiche (filtrate) | 🟢/🟡 |
| Calendario / Contatti / Documenti SAF | 🟡 (superficie reale, lettura da completare) |
| Apertura/bozza via Intent | 🔵 |
| Contenuti/storico messaggistica (WhatsApp ecc.) | ⛔ |
| Email reale (Gmail/Outlook) | 🔵 solo via modulo OAuth opzionale |

## Note
Nessuna funzionalità è dichiarata "completata/verificata" senza esserlo.
Prossimi passi concreti in `ROADMAP.md`.
