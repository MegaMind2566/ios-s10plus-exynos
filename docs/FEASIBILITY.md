# FASE 0 — Analisi di fattibilità (reality-check)

> Questo documento è la parte più importante del progetto. Dice la verità su
> **cosa è realizzabile**, **cosa non lo è**, e **a quali condizioni**, prima di
> scrivere una riga di codice di produzione. È stato richiesto esplicitamente di
> mantenere un approccio critico, verificare le ipotesi e non simulare
> funzionalità inesistenti: questo file fa esattamente questo.

Data analisi: 2026-12-12

---

## 0.1 Ambiente di generazione (dove è stato scritto questo progetto)

Il codice e i documenti di questo repository sono stati prodotti in un ambiente
cloud Linux **senza accesso di rete per l'installazione di pacchetti e senza
toolchain Android**. Conseguenze concrete e non negoziabili:

| Attività richiesta dalla specifica | Eseguibile in questo ambiente? | Perché |
|---|---|---|
| Scrivere codice sorgente (Kotlin, TypeScript, Gradle, manifest) | ✅ Sì | Nessun vincolo |
| `npm install` / `pip install` delle dipendenze | ❌ No | Rete bloccata (ENOTFOUND su registry) |
| Compilare l'APK (Android SDK, `adb`, Gradle plugin Android) | ❌ No | Android SDK assente |
| Avviare/testare su emulatore o device reale | ❌ No | Nessun emulatore, nessun device |
| Fare `wrangler deploy` su Cloudflare | ❌ No | Richiede account + rete + login |
| Verificare la connessione reale con Claude/ChatGPT | ❌ No | Richiede endpoint pubblico + account |

**Quindi questo repository è, onestamente, codice sorgente + architettura +
documentazione (FASE 0, 2 e scheletri di FASE 3/5-9).** Non è un prodotto
compilato, testato su device né distribuito. Le istruzioni per compilare,
distribuire e collegare sono in `INSTALL.md` e vanno eseguite da te sulla tua
macchina. Nessuna verifica è stata dichiarata come eseguita se non lo è stata
(vedi `TEST_REPORT.md`).

---

## 0.2 Il vincolo più duro: Android non ha un "accesso universale" alle app

La specifica chiede un "connettore universale" che legga contenuti, cronologia e
notifiche di *qualsiasi* app (WhatsApp, Telegram, Gmail, Outlook…). **Questo, su
Android non rootato e senza aggirare le protezioni (entrambi esplicitamente
vietati dalla specifica), non è tecnicamente possibile.** Il modello di
sicurezza di Android isola le app: un'app non può leggere i dati interni di
un'altra. Non esiste un'API "leggi i messaggi di WhatsApp". Quello che esiste
sono **superfici specifiche e sanzionate dal sistema operativo**, ciascuna con i
suoi permessi.

### Superfici realmente disponibili (il connettore si costruisce SU QUESTE)

| Superficie | Cosa consente davvero | Permesso / requisito | Limiti onesti |
|---|---|---|---|
| **NotificationListenerService** | Leggere le notifiche *mentre arrivano* (titolo, testo, app, timestamp) | Accesso speciale concesso a mano dall'utente in Impostazioni | NON è la cronologia dell'app. Vedi solo ciò che viene notificato, quando viene notificato. Policy Play Store molto restrittiva (ok per uso privato/sideload). |
| **CalendarContract (Content Provider)** | Leggere/creare/modificare eventi calendario | `READ_CALENDAR` / `WRITE_CALENDAR` (runtime) | Reale e affidabile. |
| **ContactsContract (Content Provider)** | Leggere contatti | `READ_CONTACTS` (runtime) | Reale e affidabile. |
| **Storage Access Framework (SAF)** | Leggere documenti scelti dall'utente | L'utente seleziona file/cartella (nessun permesso "tutto") | Solo ciò che l'utente concede esplicitamente. |
| **Intent (ACTION_SEND, ACTION_VIEW, deep link)** | *Aprire* un'app, *precompilare* un messaggio/email, *condividere* contenuti | Nessun permesso speciale | Quasi sempre serve il tap finale dell'utente nell'app di destinazione. Non è invio silenzioso. |
| **Telephony/SMS Provider** | Leggere/inviare SMS | Permessi SMS (fortemente ristretti dal Play Store) | Possibile ma delicato per policy. |
| **AppFunctions (Android 16+)** | Chiamare funzioni che le app espongono volontariamente | Dipende dall'app e dalla versione OS | Molto recente, disponibilità scarsa oggi. Da trattare come "quando presente". |
| **UsageStats / QUERY_ALL_PACKAGES** | Elenco app installate e uso | `QUERY_ALL_PACKAGES` (ristretto dal Play Store; ok sideload) + accesso Usage | Visibilità pacchetti limitata da Android 11+. |

### Cosa questo significa per gli "adattatori specifici" richiesti

La specifica elenca adattatori per WhatsApp, Telegram, Outlook, Gmail, M365,
Google/Samsung Calendar, Drive, OneDrive… La verità per categoria:

- **Messaggistica (WhatsApp, Telegram, Signal, Messenger…)**: *nessuna lettura
  della cronologia interna*. Si ottiene: visibilità a livello di **notifica**
  (filtrata), apertura chat via deep link, bozza/invio via `ACTION_SEND` con tap
  utente. WhatsApp non ha API on-device; la "WhatsApp Business Cloud API" è un
  servizio cloud lato server, a pagamento oltre le soglie, e **non** legge il tuo
  account personale. Telegram *ha* API (Bot API / MTProto), ma sono un **client
  separato** con credenziali tue, non "leggono l'app installata".
- **Email (Gmail, Outlook, M365)**: l'accesso reale e corretto passa dalle
  **API ufficiali cloud** (Gmail API, Microsoft Graph) con OAuth — non dalla
  lettura dell'app Android. Queste API hanno piani gratuiti/quota. Questo però
  sposta l'integrazione dal "bridge Android" al "server con OAuth", con le
  relative implicazioni di privacy. In alternativa: livello notifica + Intent.
- **Calendario/Contatti**: qui sì, i Content Provider di sistema funzionano
  davvero e coprono Google/Samsung/altri calendari sincronizzati sul device.
- **Drive/OneDrive**: SAF per i file sincronizzati localmente, oppure API cloud
  ufficiali con OAuth.

**Conclusione di design:** non esiste un "adattatore universale" magico. Esiste
un **insieme di superfici generiche sanzionate** + sottili wrapper per app
popolari che mappano quelle superfici. Gli adattatori "specifici" sono per lo più
preset di filtri/deep-link sopra le superfici generiche, non integrazioni
profonde. `ADAPTERS.md` contiene la matrice onesta.

> Esiste una scorciatoia tecnica — l'`AccessibilityService` per "scrapare" lo
> schermo di altre app — che *potrebbe* leggere più contenuti. **È esclusa da
> questo progetto**: è fragile, vietata di fatto dalle policy per questo uso,
> contraddice il principio "tratta i contenuti delle app come non attendibili" e
> somiglia a un aggiramento delle protezioni (vietato dalla specifica).

---

## 0.3 Il secondo vincolo: "MCP remoto gratuito senza tenere acceso un computer"

La specifica chiede: niente server a pagamento, niente computer sempre acceso, ma
anche compatibilità con Claude/ChatGPT come connettore MCP. Questi requisiti sono
**in parziale tensione** e vanno conciliati con onestà.

- Un **connettore MCP remoto** (quello che Claude/ChatGPT chiamano via rete)
  richiede un **endpoint HTTPS pubblico e raggiungibile**. Un telefono dietro NAT
  non è un server HTTPS pubblico stabile.
- Un **MCP locale (stdio)** gira sul computer dell'utente — ma la specifica
  vieta di "obbligare a tenere acceso un computer".

**Architettura che concilia i vincoli (scelta del progetto):**

```
Claude / ChatGPT  ──HTTPS (Streamable HTTP, MCP)──▶  Relay MCP su Cloudflare Worker (free)
                                                          │  (Durable Object = 1 sessione per device)
                                                          ▼
                                                   WebSocket in uscita
                                                          ▲
                                                          │ il telefono si collega IN USCITA
                                              App Android (Bridge) sul telefono
```

Il telefono **non** fa da server pubblico: apre una connessione **in uscita**
(WebSocket) verso un piccolo Worker Cloudflare che fa da relay e che espone a
Claude l'endpoint MCP. Questo sta nel **piano gratuito** di Cloudflare entro le
quote; al superamento delle quote il sistema **sospende** le funzionalità senza
addebiti (come richiesto). Nessun computer acceso è richiesto: il Worker è
serverless, il telefono mantiene il link quando è online.

**Avvertenze oneste su questa parte:**
1. I **connettori personalizzati** su Claude possono essere una funzione legata
   al piano/organizzazione dell'account. Verifica la disponibilità sul tuo
   account prima di aspettarti che "Claude si colleghi". Questo esula dal codice.
2. Cloudflare Workers free ha **limiti** (richieste/giorno, durata CPU, limiti
   Durable Objects). Per uso personale sono in genere sufficienti; per uso
   intenso possono non bastare. Il sistema deve degradare, non addebitare.
3. ChatGPT e altri client supportano MCP con modalità/versioni diverse: la
   compatibilità va **verificata sul campo**, non data per scontata.

---

## 0.4 Verdetto di fattibilità per blocco della specifica

| Blocco specifica | Fattibile a costo zero, senza root? | Note |
|---|---|---|
| App Android di configurazione/permessi/diagnostica | ✅ | Cuore realistico del progetto |
| Rilevamento dinamico app installate | ⚠️ parziale | Limiti visibilità pacchetti (Android 11+) |
| Autorizzazioni granulari, filtro on-device | ✅ | Design corretto e fattibile |
| Lettura notifiche (filtrata) | ✅ | Con accesso speciale concesso a mano |
| Lettura "contenuti/cronologia" arbitraria delle app | ❌ | Non possibile senza API ufficiali o bypass |
| Calendario / Contatti / Documenti (SAF) | ✅ | Content Provider reali |
| Preparazione bozze / apertura app via Intent | ✅ | Serve tap finale utente nella maggior parte dei casi |
| Email reale (Gmail/Outlook) | ⚠️ | Solo via API cloud ufficiali + OAuth |
| Server MCP remoto gratuito | ✅ con riserve | Cloudflare free + quote; vedi 0.3 |
| Nessun computer acceso | ✅ | Grazie al relay serverless + link in uscita |
| Automazioni "AI in background" sul telefono | ⚠️ | Vedi 0.5 |
| Livelli di autonomia, memoria, report, backup | ✅ | Logica applicativa, fattibile |
| Compilazione APK e test su device | ⛔ non in questo ambiente | Da fare sulla tua macchina |

---

## 0.5 Automazioni e "AI in background"

La specifica giustamente dice di non simulare elaborazioni AI in background se la
piattaforma non le supporta. Realtà:

- Il **telefono** può eseguire automazioni **deterministiche** (regole: "a quest'ora
  prepara X", "se arriva notifica con parola chiave Y, segnala") via `WorkManager`
  e listener di eventi. Queste non richiedono l'AI.
- Le automazioni che richiedono **ragionamento del modello** (es. "riassumi e
  decidi") dipendono da quando il **client AI** interroga il connettore. Claude
  non "gira in background sul telefono": agisce quando l'utente (o una attività
  pianificata lato client) avvia una conversazione. Il motore di automazioni
  quindi distingue, per ciascuna regola, se è **locale/deterministica** o se
  **richiede l'AI** (e quindi va eseguita quando il client è attivo). Vedi
  `ARCHITECTURE.md` §Automations.

---

## 0.6 Raccomandazione

Procedere con un prodotto **onesto e realmente utile**:
1. App Android che fa da **centro di controllo** (permessi, discovery, privacy,
   diagnostica, config) — reale e completa.
2. Bridge sulle **superfici sanzionate** (notifiche filtrate, calendario,
   contatti, SAF, Intent, AppFunctions quando presenti).
3. **Server MCP relay** su Cloudflare free con link in uscita dal telefono.
4. Adattatori "specifici" come **preset** sopra le superfici generiche, con una
   matrice che dice chiaramente cosa ciascuno può e non può fare.
5. Email/Drive profondi **solo** via API cloud ufficiali con OAuth, come modulo
   opzionale, dichiarando le implicazioni di privacy.

Tutto ciò che la specifica chiede ma non è possibile viene **dichiarato**, non
simulato.
