# PRIVACY.md

## Partenza pulita
Alla prima installazione il sistema non contiene dati personali, categorie,
automazioni attive o app autorizzate. Nessuna informazione di utilizzatori
precedenti è presente nel progetto.

## Minimizzazione e filtro on-device
Il filtro delle autorizzazioni opera **direttamente sul device prima** della
conservazione e della trasmissione. Al client AI arrivano **solo** i campi
autorizzati, già filtrati. Il server relay non persiste i contenuti personali
oltre il transito.

## Controllo dell'utente sulla memoria
L'utente può consultare, modificare, eliminare, disabilitare, **esportare** la
memoria e impostare periodi di conservazione. Non si memorizzano automaticamente
informazioni sensibili. Le supposizioni dell'AI non diventano memoria permanente
senza conferma.

## Conservazione
Periodi di conservazione configurabili per categoria di dato. Allo scadere, i
dati derivati vengono eliminati. I contenuti originali nelle app non vengono mai
toccati dall'eliminazione di categorie o memoria.

## Moduli cloud opzionali (email/drive via API ufficiali)
Se abiliti i moduli OAuth (Gmail API, Microsoft Graph, Drive), i relativi token
restano sul device/nel flusso OAuth; le implicazioni sono dichiarate al momento
dell'attivazione. Sono **opzionali** e disattivi di default.

## Trasparenza
Ogni risposta indica provenienza dei dati, data di aggiornamento ed eventuali
risultati incompleti o fonti non disponibili.
