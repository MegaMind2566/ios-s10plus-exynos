# ROADMAP.md — Piano di sviluppo per fasi

Stato: ✅ fatto in questo repo · ◐ parziale · ⬜ da fare.

- ✅ **FASE 0** Fattibilità (tecnica, economica, limiti piattaforme) → `FEASIBILITY.md`
- ⬜ **FASE 1** Inventario ambiente + installazione toolchain/skill (da fare sulla tua macchina; qui impossibile per mancanza di SDK/rete)
- ✅ **FASE 2** Architettura modulare + modello di configurazione dinamica
- ✅ **FASE 3** Server MCP con auth e strumenti (reale; deploy da fare)
- ⬜ **FASE 4** Verifica connessione reale con gli assistenti (richiede deploy + account)
- ◐ **FASE 5** Componente Android (scheletro)
- ✅ **FASE 6** Rilevamento dinamico app
- ✅ **FASE 7** Autorizzazioni granulari (modello + gate)
- ✅ **FASE 8** Collegamento sicuro device ⇄ server (link in uscita)
- ◐ **FASE 9** Adattatori generici (notifiche reali; calendario/contatti/SAF da completare)
- ◐ **FASE 10** Adattatori specifici (preset; limiti onesti in `ADAPTERS.md`)
- ⬜ **FASE 11** Configurazione dinamica, categorie, regole (UI + store)
- ⬜ **FASE 12** Automazioni (WorkManager) e report
- ◐ **FASE 13** UI (scheletro Compose + schermata App)
- ⬜ **FASE 14** Ottimizzazione prestazioni/consumi
- ⬜ **FASE 15** Test completi (vedi `TEST_REPORT.md`)
- ⬜ **FASE 16** Build, distribuzione privata, documentazione finale

## Priorità consigliate per riprendere
1. FASE 1 locale: installa Android SDK + toolchain, apri in Android Studio.
2. Completa gli adattatori reali Calendario/Contatti/SAF nel `RequestRouter`.
3. Deploy del Worker + prova `tools/list`/`tools/call` con MCP Inspector (FASE 4).
4. Wizard di configurazione + persistenza config (FASE 11).
5. Test della matrice `TEST_REPORT.md`.
