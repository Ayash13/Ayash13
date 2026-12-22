<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
  <img alt="Ayash13 — Muhammad Ayash Al-fatih" src="./assets/banner-dark.svg" width="100%" />
</picture>

Building backend gateways, full-stack TypeScript products, and systematic research tooling from Indonesia (`UTC+7`). Most recent work sits in private repositories; the systems below are the public slices worth reading.

[`linkedin/ayash13`](https://www.linkedin.com/in/ayash13/) &nbsp;·&nbsp; [`repositories (82 public)`](https://github.com/Ayash13?tab=repositories) &nbsp;·&nbsp; [`$ ping ayash13`](https://github.com/Ayash13/Ayash13/issues/new?template=ping.yml)

---

### Telemetry

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/telemetry-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/telemetry-light.svg" />
  <img alt="Ayash13 Stack and Activity Telemetry" src="./assets/telemetry-dark.svg" width="100%" />
</picture>

---

### Selected Public Systems

> Click any drawer to inspect architecture, design constraints, and stack details.

#### 1. [`kestra-rbac-gateway`](https://github.com/Ayash13/kestra-rbac-gateway) &nbsp;`JavaScript` · `Node.js 22` · `Docker`
Fail-closed RBAC, group management, namespace isolation, scoped API tokens, and audit logging sitting in front of Kestra OSS across **217/217 OpenAPI operations** without modifying Kestra source.

<details>
<summary>Inspect architecture &amp; implementation</summary>

```text
Client / CI Webhook
       │
       ▼  (Session / Scoped API Token)
┌─────────────────────────────────────────────────┐
│ kestra-rbac-gateway                             │
│  ├─ OpenAPI Operation Matcher (217/217 ops)     │
│  ├─ Fail-Closed RBAC + Namespace Wildcards      │
│  └─ Audit Logger                                │
└──────┬──────────────────────────────────────────┘
       │  internal Docker network (isolated)
       ▼
  Kestra OSS (2.x)
```

- **Why it exists:** Kestra OSS ships with flat Basic Auth only; multi-user RBAC and namespace isolation normally require Enterprise.
- **UI & Ops:** Tailwind CSS v4 admin console + all-in-one Docker Compose or attach-to-existing modes.

</details>

#### 2. [`perp-quant`](https://github.com/Ayash13/perp-quant) &nbsp;`Python`
Single-operator trend-following research & paper-trading engine for 15 Gate.io USDT perpetuals, paired with a statistical edge gate built to reject backtest overfitting.

<details>
<summary>Inspect signal model &amp; design constraints</summary>

- **Thesis:** Trend following on fat-tailed daily returns — cut losers fast, size by Wilder `ATR(14)`, and count every trial before claiming edge.
- **Signal:** Shifted Donchian channel breakout (`55/20` steady, `20/10` aggressive) gated by a `200-EMA` regime filter so the short side doesn't bleed on bear-market bounces.
- **Execution:** Supports idempotent daily-close simulation (`paper.py`) and intrabar touch entry + continuous stop checks (`live.py`).
- **Real-world constraint:** Built around retail IDR 10M capital sizing where contract quanto granularity (`1 SOL`, `0.0001 BTC`, etc.) and real fees/funding are modeled honestly.

</details>

#### 3. [`notebook-lm-gateway`](https://github.com/Ayash13/notebook-lm-gateway) &nbsp;`JavaScript` · `Playwright` · `SQLite`
Headless API gateway (`nlm::gateway`) exposing Google NotebookLM over a clean REST API, Swagger docs (`/api`), and a terminal-themed web UI (`/chat`).

<details>
<summary>Inspect gateway internals</summary>

```text
Express REST + /chat ──▶ Per-Device Session Pool (LRU) ──▶ Headless Playwright Pages
                                │
                                ▼
                         SQLite (WAL mode)
```

- **Session Isolation:** Cookie-based `nlm_uid` separates per-device conversation state and persistent history.
- **Clean DOM Extraction:** Strips inline NotebookLM citation noise to return clean text/markdown, with live cookie-expiry telemetry.

</details>

#### 4. [`belajar-go`](https://github.com/Ayash13/belajar-go) &nbsp;`Go` &nbsp;`★10`
A 27-module hands-on Go curriculum written in Indonesian — moving systematically from fundamentals (`iota`, structs, pointers, value vs pointer receivers) into interfaces, dependency injection, error wrapping, SQL, and HTTP/JSON servers.

<details>
<summary>Browse curriculum highlights (modules 01–27)</summary>

- **Core Mechanics:** Variables, constants/`iota`, error handling, structs, methods, pointers (`01`–`09`)
- **Architecture:** Interfaces as contracts, dependency injection, package boundaries, separation of concerns, error wrapping (`10`–`16`)
- **Backend Primitives:** Database integration, HTTP servers, handlers, JSON encoding/decoding (`17`–`20+`)
- **Run any module directly:** `go run main.go <1-27>`

</details>

<details>
<summary>More public builds — Applied AI, Mobile &amp; Deployment Tooling (5 repos)</summary>

| Project | Stack | What it does |
| :--- | :--- | :--- |
| [`Antivity`](https://github.com/Ayash13/Antivity) | `TypeScript` · `Next.js` · `Firebase` | Gamified walking PWA using Gemini AI to validate real-world photo missions |
| [`BISINDO-App`](https://github.com/Ayash13/BISINDO-App-Flet-Side) | `Python` · `Flet` · `ML` | Indonesian Sign Language (BISINDO) recognition desktop client + [ML pipeline](https://github.com/Ayash13/BISINDO-App-ML-Side) |
| [`Postify`](https://github.com/Ayash13/Postify) | `Dart` · `Flutter` | Mobile AI photo transformation app with scene presets and batch generation |
| [`Jalin-Deploy`](https://github.com/Ayash13/Jalin-Deploy) | `Python` · `Docker` | Automated GitHub-polling deployment agent for backend/frontend containers |
| [`Trashify`](https://github.com/Ayash13/Trashify) | `Dart` · `Flutter` | Gemastik competition mobile application |

</details>

---

<details>
<summary>Interactive Map — How the stack connects across domains</summary>

```mermaid
flowchart LR
  Core["Ayash13 · Engineering Focus"] --> GW["Gateways & Infra"]
  Core --> FS["Full-Stack & Mobile"]
  Core --> QR["Quant & Applied ML"]

  GW --> Kestra["kestra-rbac-gateway (Node.js / OpenAPI)"]
  GW --> NLM["nlm::gateway (Playwright / SQLite WAL)"]
  GW --> Deploy["Jalin-Deploy (Python / Docker)"]

  FS --> TS["TypeScript / Next.js / ERP & Portals"]
  FS --> Go["Go Services (belajar-go)"]
  FS --> Mobile["Flutter / Kotlin (Postify, Trashify)"]

  QR --> Perp["perp-quant (Donchian / ATR / Edge Gate)"]
  QR --> Bisindo["BISINDO Sign Recognition (Python / ML)"]
```

</details>

---

### Recent Public Activity

<!-- RECENT_PUBLIC:START -->
| Repository | Stack | Last Push | Notes |
| :--- | :--- | :---: | :--- |
| [`perp-quant`](https://github.com/Ayash13/perp-quant) | `Python` | `2026-12-21` | Single-operator USDT-perp trend system with statistical edge gate |
| [`kestra-rbac-gateway`](https://github.com/Ayash13/kestra-rbac-gateway) ★1 | `JavaScript` | `2026-12-14` | Fail-closed RBAC, Groups, Namespace Isolation, Scoped API Tokens & Audi... |
| [`notebook-lm-gateway`](https://github.com/Ayash13/notebook-lm-gateway) | `JavaScript` | `2026-05-22` | Headless Playwright gateway, SQLite WAL & terminal UI for NotebookLM |
| [`belajar-go`](https://github.com/Ayash13/belajar-go) ★10 | `Go` | `2026-04-16` | 27-module hands-on Go fundamentals curriculum |
| [`BISINDO-App-ML-Side`](https://github.com/Ayash13/BISINDO-App-ML-Side) | `Jupyter Notebook` | `2025-12-31` | ML training pipeline for Indonesian Sign Language recognition |
| [`BISINDO-App-Flet-Side`](https://github.com/Ayash13/BISINDO-App-Flet-Side) | `Python` | `2025-12-31` | Desktop sign-language translator built with Python & Flet |
<!-- RECENT_PUBLIC:END -->

---

### Interactive Terminal Guestbook

Click a command below to open a pre-filled issue — a GitHub Action validates your note, appends it to `/var/log/guestbook.log`, updates this README, and closes the issue automatically.

<!-- GUESTBOOK:START -->
```text
ayash13@github:~$ tail -n 6 /var/log/guestbook.log
[2026-12-22] @ayash13: init: live telemetry & issue-driven terminal online.
```
<!-- GUESTBOOK:END -->

[`[ $ ping ayash13 ]`](https://github.com/Ayash13/Ayash13/issues/new?template=ping.yml) &nbsp;&nbsp; [`[ $ ask --topic=architecture ]`](https://github.com/Ayash13/Ayash13/issues/new?labels=ping&title=ping%3A+question+about+architecture&body=Ask+away+in+one+short+line+(no+links).)

---

<!-- UPDATED_AT:START -->
<sub>Telemetry synced `2026-12-22 02:35 UTC` · Built in-repo via GitHub Actions (no external card proxies)</sub>
<!-- UPDATED_AT:END -->
