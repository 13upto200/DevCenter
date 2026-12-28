# Security Policy / Sicherheitsrichtlinie

> **Response times:** This is a small open-source project. All response times named in this repository are goals, not commitments.
>
> **Antwortzeiten:** Dies ist ein kleines Open-Source-Projekt. Alle in diesem Repository genannten Antwortzeiten sind Ziele, keine Zusagen.

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

---

## English Security Policy

### Core Security & Privacy Principles

DevCenter is designed as a **local-first desktop development suite** for Windows. It operates under strict security and data-isolation principles:

1. **100% Offline & Zero-Egress Operation by Default:**
   - All source code editing, syntax highlighting, AST static analysis, complexity calculations, encoding repair, file indexing, and PyInstaller executable compilation run completely locally on your system.
   - DevCenter contains no telemetry, analytics, background tracking, or automatic remote synchronization.

2. **System Keyring & Secret Isolation:**
   - If you opt into using the optional Claude/Anthropic AI Assistant, DevCenter does **not** write your API key to `settings.json`, debug logs, or project files.
   - Exception for old installations: a key that an older version left in `settings.json` is removed from the file and moved to the credential store. If the file cannot be cleaned, the app prints a warning and the key stays in that file. If the credential store is unavailable during this move, the old key is kept in memory for this session only and you have to enter it again later.
   - API keys are stored exclusively in the native operating system credential store (Windows Credential Manager via Python `keyring`).
   - A newly entered key is kept in process memory only if no keyring backend is installed, and rejected if an existing backend fails. Neither case writes it to disk.

3. **Redacted Workspace Export Contract:**
   - Workspace exports (`devcenter-workspace-v1.json`) automatically redact sensitive credentials, API keys, and local absolute path projections to protect confidentiality during external reviews.

4. **Safe Build Execution & Subprocess Isolation:**
   - The PyInstaller packaging pipeline operates exclusively on local project scripts specified by the user.
   - Subprocesses are spawned without elevated (Administrator) privileges and with strict working directory boundaries.

### Reporting a Vulnerability

If you discover a security vulnerability in DevCenter, please report it privately:

1. **GitHub Security Advisory (Preferred):** Open an advisory at [GitHub Security Advisories](https://github.com/dev-bricks/DevCenter/security/advisories/new) by selecting **Report a vulnerability**.
2. **Direct Security Contact:** Send an encrypted email to `kontakt@lukas-geiger-ai.de`.

**Please do not report security vulnerabilities in public issues or discussions.** We will acknowledge receipt within 48 hours, provide an initial triage assessment within 5 business days, and coordinate a fix release.

---

## Deutsche Sicherheitsrichtlinie (German)

### Sicherheits- und Datenschutzgrundsätze

DevCenter wurde als **lokale Desktop-Entwicklungsumgebung** für Windows entwickelt und folgt strikten Sicherheits- und Isolationsgarantien:

1. **100% Offline-Betrieb & Zero-Egress-Garantie:**
   - Code-Bearbeitung, statische AST-Analyse, Encoding-Korrektur, SQLite-Dateisuche und PyInstaller-Kompilierung laufen vollständig lokal ohne externe Serverkommunikation.
   - Es existieren keinerlei Telemetrie, Analyse-Tracker oder automatische Cloud-Uploads.

2. **Sichere Schlüsselverwaltung via System-Keyring:**
   - Bei optionaler Nutzung des Claude/Anthropic AI-Assistenten schreibt DevCenter den API-Schlüssel nicht in `settings.json`.
   - Ausnahme bei alten Installationen: Ein Schlüssel, den eine ältere Version in `settings.json` hinterlassen hat, wird aus der Datei entfernt und in den Schlüsselspeicher verschoben. Lässt sich die Datei nicht bereinigen, gibt die App eine Warnung aus und der Schlüssel bleibt dort stehen. Ist der Schlüsselspeicher bei diesem Umzug nicht erreichbar, bleibt der alte Schlüssel nur für diese Sitzung im Arbeitsspeicher und muss später neu eingegeben werden.
   - Ein neu eingegebener Schlüssel bleibt nur im Arbeitsspeicher, wenn kein Schlüsselspeicher installiert ist, und wird abgelehnt, wenn ein vorhandener Schlüsselspeicher einen Fehler meldet. In keinem der beiden Fälle wird er auf die Festplatte geschrieben.
   - Die Ablage erfolgt verschlüsselt im Windows Credential Manager (System-Keyring).

3. **Redigierter Workspace-Export:**
   - Exportierte Workspace-Zustände (`devcenter-workspace-v1.json`) bereinigen sensible absolute Pfade und entfernen Authentifizierungsgeheimnisse automatisch.

4. **Keine Administratorrechte erforderlich (Non-Elevation):**
   - DevCenter und PyInstaller laufen vollständig im Standard-Benutzerkontext ohne erhöhte Rechte.

### Meldung von Sicherheitslücken

Bitte melden Sie Sicherheitslücken vertraulich über die [GitHub-Schwachstellenmeldung](https://github.com/dev-bricks/DevCenter/security/advisories/new) oder per E-Mail an `kontakt@lukas-geiger-ai.de`.

Wir bestätigen den Eingang innerhalb von **48 Stunden**, bewerten die Meldung innerhalb von 5 Werktagen und stellen zeitnah einen Sicherheitspatch bereit.
