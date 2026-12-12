# INSTALL.md — Come compilare, distribuire e collegare

> Questi passi vanno eseguiti **sulla tua macchina**: l'ambiente in cui il
> progetto è stato generato non ha Android SDK né rete per installare pacchetti,
> quindi nulla qui è stato compilato o testato (vedi `TEST_REPORT.md`).

## Prerequisiti
- **Android Studio** (ultima versione) + Android SDK (compileSdk 35) + un device
  o emulatore Android 8.0+.
- **Node.js LTS** e un account **Cloudflare** gratuito (per il server relay).
- **Git**.

Verifica le versioni correnti di plugin Gradle/Kotlin/Compose in
`android-bridge/build.gradle.kts` e aggiornale se necessario: i numeri indicati
sono indicativi e vanno confermati contro i rilasci attuali.

## 1) Server MCP relay (Cloudflare Worker, gratuito)
```bash
cd mcp-server
npm install
npx wrangler login
# crea il binding Durable Object già dichiarato in wrangler.toml
npm run deploy
```
Al termine avrai un URL tipo `https://universal-mcp-connector.<subdominio>.workers.dev`.
Prova: `curl https://.../health` deve rispondere `{ "ok": true, ... }`.

> Quote: Workers free ha limiti giornalieri. Al superamento il Worker degrada
> (503) e il connettore si **sospende** senza addebiti. Non è richiesto alcun
> piano a pagamento.

## 2) App Android
```bash
cd android-bridge
# apri in Android Studio, oppure:
./gradlew assembleDebug      # richiede Android SDK installato e ANDROID_HOME
```
Installa l'APK sul device (`app/build/outputs/apk/debug/app-debug.apk`).

## 3) Pairing device ⇄ server
1. Nell'app: **Connessioni AI → Collega device**. Genera un **token di pairing**
   (salvato in Keystore) e inserisci l'URL del Worker.
2. L'app avvia il link in uscita (WebSocket) verso `/device?token=...`.
3. Concedi, **solo se vuoi**, l'accesso speciale alle notifiche in
   *Impostazioni Android → Accesso alle notifiche*. Concedi i permessi runtime
   (calendario/contatti) quando abiliti le relative capability.

## 4) Collega l'assistente AI
- **Claude**: aggiungi un **connettore MCP personalizzato** con URL
  `https://.../mcp` e header `Authorization: Bearer <token di pairing>`.
  > Verifica che il tuo piano/organizzazione supporti i connettori
  > personalizzati: è un prerequisito lato account, non del codice.
- **ChatGPT / altri client MCP**: usa l'endpoint `/mcp` secondo il meccanismo di
  connettori del client. La compatibilità va verificata sul campo.

## 5) Prova end-to-end
Chiedi all'assistente "qual è lo stato del connettore?" → dovrebbe chiamare
`get_connector_status`. Abilita un'app (es. Calendario), concedi il permesso, e
chiedi gli eventi: riceverai dati **filtrati on-device** con fonte e data.

## Disinstallazione
Rimuovi l'APK dal device, elimina il token in app (revoca), ed esegui
`npx wrangler delete` per rimuovere il Worker. Nessun dato personale resta sul
server (non viene persistito oltre il transito).
