# Universal MCP Connector per Android

Connettore MCP **universale, modulare, estensibile e indipendente
dall'utilizzatore** che consente a un assistente AI (Claude, ChatGPT, altri
client MCP) di consultare informazioni ed eseguire operazioni autorizzate sulle
app di un dispositivo Android. L'assistente continua a usare la propria
interfaccia e il proprio account; questo progetto fornisce **strumenti, bridge e
configurazione**, non un nuovo chatbot.

> ⚠️ **Leggi prima [`docs/FEASIBILITY.md`](docs/FEASIBILITY.md).** Spiega
> onestamente cosa è possibile su Android a costo zero senza root/bypass e cosa
> non lo è. Alcune richieste della specifica originale non sono tecnicamente
> realizzabili e sono dichiarate come tali, non simulate.

## Stato attuale (onesto)
Questo repository contiene **FASE 0 (fattibilità)**, **FASE 2 (architettura +
modello di configurazione)**, **FASE 3 (server MCP reale)** e gli **scheletri
FASE 5-9 (Android Bridge)**. **Non** è un prodotto compilato né testato su device:
l'ambiente in cui è stato generato non ha Android SDK né accesso di rete. Vedi
[`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) e
[`docs/TEST_REPORT.md`](docs/TEST_REPORT.md). La compilazione dell'APK, il deploy
del server e il collegamento all'AI si eseguono sulla tua macchina seguendo
[`docs/INSTALL.md`](docs/INSTALL.md).

## Architettura (tre livelli)
- **Android Bridge** (Kotlin/Compose) — discovery, permessi granulari, filtro
  on-device, accesso alle superfici sanzionate, link in uscita.
- **MCP Server relay** (TypeScript/Cloudflare Worker free) — espone gli strumenti
  all'AI, autentica il device, inoltra le chiamate al telefono.
- **AI Client** — Claude/ChatGPT/altri, via connettore MCP.

Dettagli: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Principi
- Parte **vuoto**: nessun dato personale, categoria, automazione o app
  autorizzata. Nessun dato di utilizzatori precedenti nel codice.
- Ogni app parte **disabilitata**; l'utente abilita esplicitamente.
- **Autorizzazione finale sul device**, verificata a ogni operazione.
- **Costo aggiuntivo zero**: open source + piani gratuiti; al superamento delle
  quote il sistema **sospende** senza addebiti.
- Contenuti delle app trattati come **dati non attendibili** (anti
  prompt-injection).
- Niente root, niente bypass, nessun uso delle credenziali degli assistenti.

## Sezioni dell'app (GUI)
Home · Applicazioni · Connessioni AI · Autorizzazioni · Organizzazione ·
Preferenze · Automazioni · Report · Memoria · Privacy · Diagnostica ·
Impostazioni · Backup e ripristino.

## Struttura del repo
```
mcp-server/      Server MCP relay (Cloudflare Worker, TypeScript)
android-bridge/  App Android (Kotlin, Jetpack Compose)
docs/            Fattibilità, architettura, sicurezza, privacy, permessi, ecc.
AI_PROMPT.md     Prompt operativo generico per gli assistenti AI
```

## Licenza
MIT (vedi `LICENSE`). Scelta coerente col vincolo di costo zero e open source.
