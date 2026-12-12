# CONFIGURATION.md — Modello di configurazione dinamica

Tutto è configurabile via GUI o (dove consentito) via conversazione con l'AI con
conferma per le modifiche sensibili. Nessuna categoria/automazione predefinita.
Formato di riferimento: JSON (serializzato su DataStore cifrato).

## Schema (riferimento, versione 1)

```jsonc
{
  "schemaVersion": 1,
  "locale": { "language": null, "timezone": null, "dateFormat": null, "timeFormat": null },
  "aiClients": [
    // { "id": "...", "type": "claude" | "chatgpt" | "generic-mcp", "label": "...", "pairingTokenRef": "keystore://..." }
  ],
  "accounts": [
    // account collegati per-app (nessuna password: solo riferimenti/OAuth opzionale)
  ],
  "apps": [
    // una entry per app abilitata; assente = disabilitata
    // {
    //   "packageId": "com.whatsapp",
    //   "enabled": false,
    //   "autonomyLevel": 0,              // 0..4, vedi sotto
    //   "capabilities": { "readNotifications": false, "openViaIntent": false, ... },
    //   "filters": { "keywords": [], "timeWindows": [], "contacts": [], "period": null },
    //   "accessMode": "revocable"        // temporary | revocable | suspended | revoked
    // }
  ],
  "privacy": { "retentionDays": null, "storeContent": false, "biometricLock": false },
  "sync": { "frequency": null, "activeHours": null },
  "autonomy": { "global": 0 },           // default globale
  "categories": [],                      // create solo dall'utente o proposte e confermate
  "classificationRules": [],
  "automations": [],
  "reports": [],
  "memory": { "entries": [], "retentionByType": {} }
}
```

## Livelli di autonomia
Configurabili globalmente, per app, per account, per categoria e per singola
operazione. La regola più restrittiva prevale.

| Livello | Nome | Cosa consente |
|---|---|---|
| 0 | Disabilitato | Nessun accesso |
| 1 | Consultazione | Solo lettura di informazioni autorizzate |
| 2 | Assistenza | Analizza, suggerisce, prepara bozze |
| 3 | Esecuzione controllata | Esegue **dopo conferma esplicita** |
| 4 | Automazione configurata | Esegue operazioni specifiche pre-autorizzate e circoscritte |

**Conferma esplicita sempre richiesta** (qualunque livello) per: invio
comunicazioni, telefonate, eliminazioni, condivisione documenti, operazioni
economiche, modifica autorizzazioni, condivisione di dati personali, inviti a
terzi.

## Configurazione iniziale (wizard)
Tutte le voci sono **facoltative e saltabili**; completabili/modificabili in
qualsiasi momento: lingua, fuso, formati, client AI, account, app accessibili,
autorizzazioni per app, livello autonomia, privacy, conservazione, frequenza
sync, orari attività, categorie, regole, automazioni, preferenze comunicazione.

## Config via conversazione
Strumenti MCP dedicati (`create_category`, `prepare_automation`, …) permettono
di proporre configurazioni; le modifiche **sensibili** richiedono conferma sul
device prima di diventare permanenti.

## Regole senza ricompilazione
Categorie, regole di classificazione e automazioni sono **dati**: si creano,
modificano ed eliminano senza ricompilare. L'eliminazione di una categoria non
tocca i contenuti originali nelle app.
