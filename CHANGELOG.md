# CHANGELOG

## [0.1.0] - 2026-12-12
### Added
- FASE 0: analisi di fattibilità e reality-check (`docs/FEASIBILITY.md`).
- FASE 2: architettura a tre livelli e modello di configurazione dinamica.
- FASE 3: server MCP relay (Cloudflare Worker) con protocollo MCP JSON-RPC,
  Durable Object per device, auth di pairing, relay WebSocket, rate limiting,
  sanitizzazione anti prompt-injection, catalogo di 36 strumenti.
- Android Bridge (scheletro): manifest, Gradle, modello dati, PermissionStore,
  AppDiscovery, NotificationListener con esclusioni, SecretStore (Keystore),
  DeviceLinkClient/Service, BootReceiver, RequestRouter, UI Compose iniziale.
- Documentazione: README, ARCHITECTURE, SECURITY, PRIVACY, PERMISSIONS,
  CONFIGURATION, ADAPTERS, INSTALL, ROADMAP, PROJECT_STATUS, TEST_REPORT,
  AGENTS, CLAUDE, AI_PROMPT.

### Note
- Non compilato né testato in questo ambiente (no Android SDK, no rete). Vedi
  `docs/TEST_REPORT.md`.
