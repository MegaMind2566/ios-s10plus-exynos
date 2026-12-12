# PERMISSIONS.md — Modello di autorizzazioni granulari

## Principi
- Ogni app parte **disabilitata**. Installare una nuova app **non** concede nulla.
- Autorizzazioni **indipendenti per ogni app**.
- Verifica **sul device prima di ogni operazione**.
- La regola **più restrittiva prevale** in caso di conflitto.
- L'AI **non** può ampliare i propri privilegi.

## Tipi di autorizzazione (quando tecnicamente disponibili)
Lettura notifiche · lettura contenuti · lettura metadati · storico autorizzato ·
ricerca · allegati · documenti selezionati · contatti · calendario ·
preparazione risposte · creazione bozze · creazione appuntamenti · promemoria ·
apertura app · esecuzione azioni autorizzate.

> Nota di realtà (vedi FEASIBILITY §0.2): "lettura contenuti/storico" è
> disponibile **solo** dove esiste una superficie sanzionata (Content Provider,
> API ufficiale) o a livello notifica. Per molte app di messaggistica non è
> tecnicamente disponibile: la capability sarà marcata "non supportata".

## Filtri configurabili
Account · contatti · conversazioni · gruppi · canali · cartelle · tipo di
contenuto · periodo · fascia oraria · parole chiave · etichette · categorie
utente.

## Modalità di accesso
- Temporaneo (a scadenza)
- Permanente revocabile
- Sospensione temporanea
- Revoca immediata
- Disconnessione generale
- Cancellazione dei dati associati

## Permessi Android sottostanti (runtime/special)
| Capability | Permesso Android |
|---|---|
| Notifiche | Accesso speciale `NotificationListenerService` (concesso a mano) |
| Calendario | `READ_CALENDAR`, `WRITE_CALENDAR` |
| Contatti | `READ_CONTACTS` |
| Documenti | SAF (nessun permesso globale; selezione utente) |
| Elenco app | `QUERY_ALL_PACKAGES` (sideload) + Usage Access |
| SMS (opz.) | permessi SMS (ristretti) |
| AppFunctions | dipende da OS/app (Android 16+) |

## Esclusioni non superabili
OTP, password, credenziali, gestori password, app bancarie, token di sessione,
notifiche sensibili di sistema. Non configurabili come "accessibili".
