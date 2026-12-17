# Assignments

Owned by the human. Agents read this file and never edit it. To reassign a milestone, change
the table on `main`.

| Milestone | Builder | Reviewer | Branch | Lane | Can start when |
|---|---|---|---|---|---|
| M0 Scaffold | Claude | Codex | `claude/m0-scaffold` | main line | now |
| M1 Data model and dimensions | Claude | Codex | `claude/m1-data-model` | main line | M0 merged |
| M2 Inventory and locations API | Claude | Codex | `claude/m2-inventory-api` | main line | M1 merged |
| M3 Map and location panel | Claude | Codex | `claude/m3-map` | main line | M2 merged |
| M4 Search | Claude | Codex | `claude/m4-search` | lane A | M3 merged |
| M5 Layout editor and QR labels | Claude | Codex | `claude/m5-layout-editor` | lane A | M4 merged |
| M6 Scan pipeline (backend) | Codex | Claude | `codex/m6-scan-pipeline` | lane B | M3 merged (runs alongside M4–M5) |
| M7 Scan UI | Codex | Claude | `codex/m7-scan-ui` | main line | M5 and M6 merged |
| M8 Auth, roles, history | Claude | Codex | `claude/m8-auth` | main line | M7 merged |
| M9 Deploy and PWA | Codex | Claude | `codex/m9-deploy` | main line | M8 merged |

Why this split: one agent lays the foundation (M0–M3) so conventions stay consistent, and the
other reviews every line of it, so both know the codebase before the parallel window. M4–M5
and M6 touch different areas, so they can run at the same time. M7 goes to the agent that
built the scan backend in M6.
