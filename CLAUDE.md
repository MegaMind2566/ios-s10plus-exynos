# CLAUDE.md

Istruzioni per Claude Code (o altro agente) che lavora su questo repo. Vedi
`AGENTS.md` per le regole complete; questo file è la sintesi operativa.

## Priorità
1. Mantieni l'**onestà tecnica**: non spacciare stub per funzionalità complete,
   non inventare comandi/pacchetti/dipendenze, verifica le versioni correnti.
2. Aggiorna sempre `docs/PROJECT_STATUS.md`, `docs/TEST_REPORT.md` e
   `CHANGELOG.md` quando cambi qualcosa.
3. Rispetta la separazione dei livelli e il principio "autorizzazione sul device".

## Comandi utili (sulla macchina giusta)
```bash
# Server
cd mcp-server && npm install && npm run typecheck && npm run dev
# Android
cd android-bridge && ./gradlew assembleDebug
```

## Cosa NON fare
- Non aggiungere dipendenze superflue o a pagamento.
- Non introdurre root/bypass/scraping.
- Non memorizzare contenuti personali sul server.
- Non dichiarare verifiche non eseguite.

## Build/typecheck non eseguibili senza toolchain
Se l'ambiente non ha Android SDK o rete (come quello di generazione iniziale),
**dichiaralo** e limita l'output a codice + documentazione, senza simulare build
o test.
