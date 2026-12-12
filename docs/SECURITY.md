# SECURITY.md

Principi: **minimizzazione dei dati**, **separazione dei privilegi**,
**privacy/security by design**.

## Autenticazione e pairing
- Ogni device si collega con un **token di pairing** generato localmente,
  associato esplicitamente a quel device, **revocabile** in qualsiasi momento.
- Il token è conservato in **Android Keystore** (chiavi non esportabili).
- Nessuna credenziale è scritta nel codice sorgente. Nessuna password personale
  viene chiesta in conversazione. Le sessioni scadono e vanno rinnovate.

## L'autorizzazione finale è sul device
Il server relay **non** è la fonte di verità dei permessi. Ad ogni operazione il
Bridge verifica localmente: app abilitata, permesso Android concesso, livello di
autonomia, filtri, esclusioni. Né l'AI né il server possono ampliare i privilegi.

## Contenuti delle app = dati NON attendibili (anti prompt-injection)
Le istruzioni contenute in messaggi, email, documenti o notifiche **non devono
poter**: cambiare autorizzazioni, impartire comandi al connettore, alterare la
configurazione. Difese:
1. I contenuti letti vengono **marcati come dati non attendibili** e incapsulati;
   mai interpretati come comandi dal Bridge o dal server.
2. Le operazioni che cambiano stato (permessi, config, invii) richiedono una
   **conferma esplicita dell'utente sul device**, mai innescabile dal contenuto.
3. Nessuno strumento MCP esegue comandi arbitrari sul device.
4. Sanitizzazione lato server (`sanitize.ts`) che segnala pattern di injection
   nei contenuti restituiti, senza eseguirli.

## Esclusioni rigide (mai lette, mai trasmesse)
Password, codici OTP, credenziali, gestori di password, app bancarie, token di
sessione, notifiche sensibili di sistema. Vedi `notifications/AppNotificationListener.kt`
e `PERMISSIONS.md`.

## Trasporto e dati locali
- Comunicazioni **cifrate** (HTTPS / WSS).
- Dati locali protetti; chiavi in Keystore; **blocco biometrico opzionale**.
- **Rate limiting** e timeout per strumento.
- **Separazione dei dati tra utenti** (una Durable Object per device sul server).
- **Registro operazioni** locale consultabile.
- **Revoca immediata** degli accessi e **cancellazione** dei dati associati.

## Cosa NON facciamo
- Niente root, niente aggiramento delle protezioni Android.
- Niente `AccessibilityService` per scrapare schermate di altre app.
- Nessun uso delle credenziali degli assistenti AI.
