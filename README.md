<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
  <img alt="Ayash13 — Muhammad Ayash Al-fatih" src="./assets/banner-dark.svg" width="100%" />
</picture>

Software Engineer currently in the banking industry — building Go services, microservices, and backend systems from Indonesia (`UTC+7`). The telemetry below reflects combined public + private numbers, while the showcase highlights my pinned repositories.

[`linkedin/ayash13`](https://www.linkedin.com/in/ayash13/) &nbsp;·&nbsp; [`pinned repositories`](https://github.com/Ayash13?tab=repositories) &nbsp;·&nbsp; [`$ ping ayash13`](https://github.com/Ayash13/Ayash13/issues/new?template=ping.yml)

---

### Telemetry (Public + Private Numbers)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/telemetry-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/telemetry-light.svg" />
  <img alt="Ayash13 Stack and Activity Telemetry" src="./assets/telemetry-dark.svg" width="100%" />
</picture>

---

### Pinned Repositories

<!-- PINNED_INDEX:START -->
| Pinned Repository | Stack | Last Push | Focus |
| :--- | :--- | :---: | :--- |
| [`Postify`](https://github.com/Ayash13/Postify) | `Dart` | `2025-11-19` | Flutter AI image generation & scene transformation app |
| [`belajar-go`](https://github.com/Ayash13/belajar-go) ★10 | `Go` | `2026-04-16` | 27-module hands-on Go fundamentals curriculum |
| [`Antivity`](https://github.com/Ayash13/Antivity) | `TypeScript` | `2025-12-28` | Gamified walking PWA with Gemini AI photo mission validation |
| [`BISINDO-App-Flet-Side`](https://github.com/Ayash13/BISINDO-App-Flet-Side) | `Python` | `2025-12-31` | Indonesian Sign Language (BISINDO) desktop recognition app in Python/Flet |
| [`notebook-lm-gateway`](https://github.com/Ayash13/notebook-lm-gateway) | `JavaScript` | `2026-05-22` | Headless Playwright gateway, SQLite WAL & terminal UI for NotebookLM |
| [`kestra-rbac-gateway`](https://github.com/Ayash13/kestra-rbac-gateway) ★1 | `JavaScript` | `2026-12-14` | Fail-closed RBAC, Groups, Namespace Isolation, Scoped API Tokens & Audi... |
<!-- PINNED_INDEX:END -->

> Expand any drawer below to inspect architecture, stack choices, and implementation notes.

<details>
<summary><strong>1. kestra-rbac-gateway</strong> — Fail-closed RBAC &amp; namespace isolation for Kestra OSS (217/217 API ops)</summary>

```text
Client / CI Webhook
       │
       ▼  (Session / Scoped API Token)
┌─────────────────────────────────────────────────┐
│ kestra-rbac-gateway (Node.js 22 + Tailwind v4)  │
│  ├─ OpenAPI Operation Matcher (217/217 ops)     │
│  ├─ Fail-Closed RBAC + Namespace Wildcards      │
│  └─ Audit Logger                                │
└──────┬──────────────────────────────────────────┘
       │  internal Docker network (isolated)
       ▼
  Kestra OSS (2.x)
```

- **Problem solved:** Kestra OSS ships with flat Basic Auth only; multi-user RBAC, groups, and per-namespace permissions normally require Kestra Enterprise.
- **Approach:** Sits in front of a network-isolated Kestra instance and enforces granular permissions across 100% of Kestra's REST API without modifying upstream source.
- **Repo:** [`Ayash13/kestra-rbac-gateway`](https://github.com/Ayash13/kestra-rbac-gateway) (`JavaScript` · `Docker Compose`)

</details>

<details>
<summary><strong>2. notebook-lm-gateway</strong> — Headless Playwright API gateway &amp; terminal UI for NotebookLM</summary>

```text
Express REST + /chat + /api (Swagger)
       │
       ▼  (nlm_uid cookie isolation)
┌─────────────────────────────────────────────────┐
│ Session Pool (LRU-evicted Playwright pages)     │
│  ├─ Headless Chromium + Google session monitor  │
│  └─ DOM citation stripper ──▶ SQLite (WAL mode) │
└─────────────────────────────────────────────────┘
```

- **Interfaces:** Exposes REST endpoints, Swagger docs (`/api`), and a terminal-themed web chat UI (`/chat`).
- **Engineering details:** Pre-warmed Playwright page pooling with LRU eviction, per-device SQLite WAL persistence, and live cookie-expiry tracking.
- **Repo:** [`Ayash13/notebook-lm-gateway`](https://github.com/Ayash13/notebook-lm-gateway) (`JavaScript` · `Playwright` · `SQLite`)

</details>

<details>
<summary><strong>3. belajar-go</strong> — 27-module hands-on Go curriculum in Indonesian (★10)</summary>

- **Scope:** Progressive modules from language mechanics (`iota`, error handling, structs, value vs pointer receivers, pointers) to architecture (interfaces as contracts, dependency injection, separation of concerns, error wrapping) and backend primitives (DB integration, HTTP servers, handlers, JSON).
- **Runner:** Execute the entire suite or jump straight into any lesson with `go run main.go <1-27>`.
- **Repo:** [`Ayash13/belajar-go`](https://github.com/Ayash13/belajar-go) (`Go`)

</details>

<details>
<summary><strong>4. Antivity</strong> — Gamified walking PWA with Gemini AI mission validation</summary>

- **Core loop:** Daily dynamic walking missions (e.g., find specific real-world objects) validated by `@google/generative-ai`, paired with badge unlocks, photo journals (`/journal`, `/profile/[uid]/photos`), and social profiles.
- **Stack:** Next.js 14 App Router, React 19, TypeScript, Firebase, and Radix UI primitives packaged as an installable PWA.
- **Repo:** [`Ayash13/Antivity`](https://github.com/Ayash13/Antivity) (`TypeScript` · `Next.js` · `Firebase`)

</details>

<details>
<summary><strong>5. BISINDO-App-Flet-Side</strong> — Real-time Indonesian Sign Language desktop translator</summary>

- **Architecture:** Modular Flet desktop UI (`components/sidebar.py`, `components/main_content.py`, `pages/`) wired to real-time gesture detection (`core/detection.py`, serialized `model.p`, `label_dict.json`) and PyInstaller bundling (`BisindoApp.spec`).
- **Goal:** Accessible, offline-capable BISINDO sign-to-text translation built for the deaf and hard-of-hearing community.
- **Repo:** [`Ayash13/BISINDO-App-Flet-Side`](https://github.com/Ayash13/BISINDO-App-Flet-Side) (`Python` · `Flet` · `ML`)

</details>

<details>
<summary><strong>6. Postify</strong> — Flutter AI photo transformation app with scene presets &amp; batching</summary>

- **Workflow:** Upload up to 3 photos at once from camera/gallery, blend predefined scenes (Beach, City, Mountain, Road Trip, Sunset, etc.) with custom prompts, generate up to 3 variations per photo, and save/share locally.
- **Stack:** Flutter (`GetX`, `flutter_animate`), Firebase Auth, Cloud Firestore, Firebase Storage, and Cloud Functions.
- **Repo:** [`Ayash13/Postify`](https://github.com/Ayash13/Postify) (`Dart` · `Flutter` · `Firebase`)

</details>

<details>
<summary>Interactive Map — Pinned systems across domains</summary>

```mermaid
flowchart LR
  Core["Ayash13 · Pinned Systems"] --> GW["Gateways & Tooling"]
  Core --> APP["Web & Mobile Apps"]
  Core --> LEARN["Systems & ML"]

  GW --> Kestra["kestra-rbac-gateway (Node.js / OpenAPI)"]
  GW --> NLM["notebook-lm-gateway (Playwright / SQLite)"]

  APP --> Antivity["Antivity (Next.js / Gemini / PWA)"]
  APP --> Postify["Postify (Flutter / Firebase Functions)"]

  LEARN --> Go["belajar-go (27 Go Modules)"]
  LEARN --> Bisindo["BISINDO-App-Flet-Side (Python / Flet)"]
```

</details>

---

### Interactive Shell (`ayash13-sh`)

Click any command below to open a pre-filled issue — GitHub Actions executes it, updates the terminal screen & scoreboard, and closes the issue automatically.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/terminal-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/terminal-light.svg" />
  <img alt="Ayash13 Interactive Terminal" src="./assets/terminal-dark.svg" width="100%" />
</picture>

[`[ $ ping "<note>" ]`](https://github.com/Ayash13/Ayash13/issues/new?template=ping.yml) &nbsp;·&nbsp; [`[ $ rps rock ]`](https://github.com/Ayash13/Ayash13/issues/new?labels=ping&title=cmd%3A+rps+rock&body=Hit+Submit+new+issue+to+throw+rock+against+ayash13-bot.) &nbsp;·&nbsp; [`[ $ rps paper ]`](https://github.com/Ayash13/Ayash13/issues/new?labels=ping&title=cmd%3A+rps+paper&body=Hit+Submit+new+issue+to+throw+paper+against+ayash13-bot.) &nbsp;·&nbsp; [`[ $ rps scissors ]`](https://github.com/Ayash13/Ayash13/issues/new?labels=ping&title=cmd%3A+rps+scissors&body=Hit+Submit+new+issue+to+throw+scissors+against+ayash13-bot.) &nbsp;·&nbsp; [`[ $ coffee ]`](https://github.com/Ayash13/Ayash13/issues/new?labels=ping&title=cmd%3A+coffee&body=Hit+Submit+new+issue+to+brew+a+cup+in+the+terminal.)

<details>
<summary><code>$ cat whoami.json</code> &amp; raw terminal log</summary>

```json
{
  "handle": "Ayash13",
  "role": "Software Engineer",
  "industry": "Banking",
  "focus": ["Go", "Microservices", "Backend Gateways"],
  "timezone": "Asia/Jakarta (UTC+7)",
  "default_policy": "fail-closed",
  "pinned_focus": 6,
  "hidden_iceberg": "52 private repos"
}
```

<!-- GUESTBOOK:START -->
```text
ayash13@github:~$ tail -n 5 /var/log/guestbook.log
[2026-12-22] @ayash13 $ init --shell -> interactive terminal ready — try $ rps, $ coffee, or $ ping.
```
<!-- GUESTBOOK:END -->

</details>

---

<!-- UPDATED_AT:START -->
<sub>Telemetry synced `2026-12-22 03:49 UTC` · Public + private aggregate counts (private names omitted)</sub>
<!-- UPDATED_AT:END -->
