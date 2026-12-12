# TEST_REPORT.md

Data: 2026-12-12.

## Dichiarazione di onestà
**Nessun test è stato eseguito.** L'ambiente di generazione non dispone di:
- Android SDK / emulatore / device reale → impossibile compilare ed eseguire l'app;
- accesso di rete ai registry → impossibile `npm install` / typecheck del server;
- account Cloudflare / endpoint pubblico → impossibile deploy e prova MCP reale.

Di conseguenza **non** è stata verificata la compilazione, né l'esecuzione, né la
connessione con alcun assistente AI. Dichiarare il contrario violerebbe il
principio "non dichiarare mai completata una verifica non eseguita".

## Test previsti (da eseguire sulla tua macchina)
Matrice richiesta dalla specifica §21, con come verificarli:

| Caso | Come testarlo |
|---|---|
| Prima installazione / configurazione vuota | avvio pulito, nessuna app abilitata |
| Configurazione personalizzata | abilita 1-2 app, concedi permessi |
| Revoca permessi / sospensione | verifica che le chiamate tornino `not_authorized` |
| Nuova app installata | deve restare disabilitata |
| Disinstallazione / aggiornamento app | discovery aggiornata |
| Notifiche duplicate/raggruppate | dedup su `key` |
| Contenuti sensibili (OTP, banche) | devono essere esclusi/oscurati |
| Connessione MCP | `tools/list` e un `tools/call` end-to-end |
| Telefono offline / cambio rete / riavvio | reconnect con backoff, BootReceiver |
| Sessioni scadute | token revocato → 401 |
| Superamento quote free | Worker 503, connettore sospeso, nessun addebito |
| Conflitti tra regole | la più restrittiva prevale |
| Backup/ripristino | ripristino richiede nuove autorizzazioni |
| Consumo energetico | profiling con app online idle |

## Strumenti di test consigliati
- Server: `vitest` + `@cloudflare/vitest-pool-workers`; **MCP Inspector** per il
  protocollo; `wrangler dev` per il locale.
- Android: JUnit + Robolectric (unit), Espresso/Compose UI test (strumentati).
- Usare **dati fittizi** durante sviluppo e test preliminari.
