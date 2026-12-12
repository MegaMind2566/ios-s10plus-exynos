# ARCHITECTURE.md — Architettura tecnica (FASE 2)

Connettore MCP universale per Android. Progetto generico, modulare, estensibile,
indipendente dall'utilizzatore. Nessun dato personale è codificato nel progetto.

## Panoramica a tre livelli

```
┌─────────────────────────────────────────────────────────────────┐
│ LIVELLO C — AI CLIENT   (Claude, ChatGPT, altri client MCP)       │
│   Usa la propria interfaccia e il proprio account. Chiama gli     │
│   strumenti MCP via HTTPS. Non contiene logica del connettore.    │
└───────────────▲───────────────────────────────────────────────────┘
                │  MCP over Streamable HTTP (HTTPS)
┌───────────────┴───────────────────────────────────────────────────┐
│ LIVELLO B — MCP SERVER (relay)   TypeScript / Cloudflare Worker     │
│   • Espone gli strumenti MCP al client AI                           │
│   • Autentica il device (token di pairing revocabile)               │
│   • Inoltra le richieste al telefono via WebSocket                  │
│   • NON è la sede dell'autorizzazione finale (lo è il device)       │
│   • Memorizzazione minima dei dati personali (privacy by design)    │
└───────────────▲───────────────────────────────────────────────────┘
                │  WebSocket in uscita dal telefono (nessun server pubblico sul telefono)
┌───────────────┴───────────────────────────────────────────────────┐
│ LIVELLO A — ANDROID BRIDGE   Kotlin / Jetpack Compose               │
│   • Discovery app, gestione permessi granulari                      │
│   • Accesso alle SOLE superfici sanzionate e autorizzate            │
│   • Filtro on-device PRIMA di trasmettere (minimizzazione)          │
│   • Verifica autorizzazioni ad ogni operazione                      │
│   • Keystore, revoca, log operazioni, controllo privacy             │
└─────────────────────────────────────────────────────────────────────┘
```

Principio chiave: **l'autorizzazione finale vive sul device**, non sul server. Il
server non può ampliare i privilegi; il client AI non può ampliare i privilegi.
Il device verifica ogni richiesta contro la configurazione locale prima di
rispondere, e filtra i contenuti prima di trasmetterli.

## Separazione rigorosa dei concern

Moduli indipendenti, come richiesto dalla specifica (§2):

| Modulo | Responsabilità | Dove vive |
|---|---|---|
| Motore del connettore | Protocollo, routing richieste, verifica autorizzazioni | Server + Bridge |
| Integrazioni (adattatori) | Mappare superfici Android in capability | Bridge |
| Configurazione utente | Lingua, account, livelli autonomia, privacy | Bridge (locale) |
| Preferenze | Comunicazione, orari, sync | Bridge (locale) |
| Regole operative | Classificazione, automazioni | Bridge (locale) |
| Autorizzazioni | Per-app, per-account, per-operazione | Bridge (locale, fonte di verità) |
| Automazioni | Trigger deterministici + handoff all'AI | Bridge |
| Dati personali | Mai nel codice, mai oltre il necessario | Bridge (locale, cifrato) |
| Memoria contestuale | Preferenze/regole/istruzioni confermate | Bridge (locale, esportabile) |

Nessuno di questi contiene valori hard-coded legati a un utente. Tutto è vuoto
alla prima installazione.

## Livello A — Android Bridge (moduli)

- `discovery/` — rilevamento dinamico app via `PackageManager` (con i limiti di
  visibilità di Android 11+). Ogni app parte **disabilitata**.
- `permissions/` — store locale delle autorizzazioni granulari (DataStore).
  Fonte di verità. Supporta temporaneo/permanente/sospeso/revocato.
- `notifications/` — `NotificationListenerService` con **filtro on-device** per
  app, parole chiave, fascia oraria, esclusioni (OTP, banche, password manager).
- `adapters/` — adattatori generici (Notifiche, Calendario, Contatti, SAF,
  Intent, AppFunctions) + preset per app popolari. Ogni adattatore **dichiara**
  capability, permessi, limiti.
- `mcp/` — client del link verso il server (WebSocket in uscita), serializza
  richieste/risposte, applica rate limiting e timeout.
- `security/` — Android Keystore, token di pairing, blocco biometrico opzionale.
- `config/`, `memory/`, `automations/`, `reports/` — logica applicativa locale.

## Livello B — MCP Server (relay)

- Implementa il protocollo MCP (handshake, `tools/list`, `tools/call`) su
  **Streamable HTTP**.
- Ogni sessione device = una **Durable Object** (isolamento tra utenti).
- Autentica con **token di pairing** per-device, revocabile; nessuna credenziale
  degli assistenti AI è usata o memorizzata.
- Inoltra la chiamata strumento al device e attende la risposta già filtrata.
- **Non** persiste contenuti personali oltre il transito; log minimi e anonimi.

## Livello C — AI Client

- Nessun codice proprietario del fornitore nel protocollo. Adattamenti per
  singolo client solo se richiesti dalle sue caratteristiche.
- La compatibilità con ciascun client/versione/piano va verificata (vedi
  `FEASIBILITY.md` §0.3).

## Flusso di una richiesta (esempio: `get_calendar_events`)

1. L'utente chiede a Claude "che impegni ho domani?".
2. Claude chiama lo strumento MCP `get_calendar_events` sul server relay.
3. Il server verifica il token di pairing e inoltra al device via WebSocket.
4. Il Bridge verifica: l'app Calendario è **abilitata**? permesso `READ_CALENDAR`
   concesso? livello di autonomia ≥ 1 (consultazione)? filtri (account/periodo)?
5. Se sì, legge dal Content Provider, **filtra on-device**, restituisce solo i
   campi autorizzati, con provenienza e data aggiornamento.
6. Il server rilancia la risposta a Claude. Nessun contenuto resta sul server.

## Automazioni (vedi FEASIBILITY §0.5)

Ogni automazione dichiara se è **locale/deterministica** (eseguibile dal
`WorkManager` senza AI) o se **richiede l'AI** (eseguita quando il client è
attivo / tramite le attività pianificate del client). Non si simula ragionamento
AI in background.

## Modello di sicurezza (sintesi; dettagli in SECURITY.md)

- Autorizzazione finale sul device, verificata ad ogni operazione.
- Contenuti delle app = **dati non attendibili**; difese anti prompt-injection
  indiretta (le istruzioni dentro messaggi/email/notifiche non possono cambiare
  permessi o comandare il connettore).
- Minimizzazione: filtro prima di conservare/trasmettere.
- Esclusioni rigide: OTP, credenziali, notifiche sensibili di sistema.

## Estensibilità

Nuovi adattatori si aggiungono implementando l'interfaccia `Adapter` (dichiara
capability/permessi/limiti) senza toccare il motore. Nuovi strumenti MCP si
registrano nel registro strumenti. Nessuna ricompilazione per cambiare regole,
categorie o automazioni (sono dati di configurazione).
