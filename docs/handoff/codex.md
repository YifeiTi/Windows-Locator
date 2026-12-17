# Codex handoff

Only Codex edits this file. Update it at the end of every session, finished or not.
Write it for a fresh session that has no chat history.

## Current
- Milestone: onboarding only; M0 scaffold remains the other agent's assignment.
- Role: reviewer for M0–M5 and M8; builder for M6, M7, and M9 (see docs/ASSIGNMENTS.md).
- Branch: `codex/m0-onboarding`, rebased on `origin/main` at `afe482e`.
- PR: [#1 — Codex onboarding](https://github.com/YifeiTi/Windows-Locator/pull/1), ready for review,
  targeting `main`.
- State: onboarding complete; no application code written or milestone implementation started.

## Done this session
- Read AGENTS.md, all of docs/PLAN.md (especially §9), docs/COLLABORATION.md,
  docs/ASSIGNMENTS.md, docs/DECISIONS.md, both handoff files, and the PR template.
- During initial onboarding, fetched origin, verified a clean starting tree, and reviewed the
  available origin/main log (one starter-document commit). The repository has no application,
  Makefile, or test suite yet.
- Confirmed the project: a phone-friendly PWA with a tappable store map, size/detail search,
  and location-specific photo scans that propose inventory changes for human review.
- Confirmed the safety boundaries: integer sixteenths via dimensions.py, width × height,
  inventory service plus event in the same transaction, scan commit as the only AI-to-inventory
  path, and size prefill only for final clear label readings. Visual estimates stay hints;
  server readability rules are pure, tested, and never upgrade the model rating.
- No implementation decisions made; docs/DECISIONS.md remains unchanged. No migrations,
  dependencies, generated files, secrets, or real store photos added.
- Documentation diff check passed. Committed with the required trailer, rebased on origin/main,
  pushed this branch, and opened draft PR #1. The GitHub connector returned 404; PR creation
  succeeded through the GitHub API using the existing local Git authentication.
- Follow-up: fetched origin twice, read the Claude protocol, assignments, decisions, both
  handoffs, AGENTS.md Hard rule 5 / Conventions / Code Review Rules, and PLAN §§5 and 9.
  Rebased onto `afe482e`, keeping the full Codex handoff when it conflicted with the template.
- The fetched main contains the Claude naming changes, but not the stated six M6 resolutions:
  its relevant AGENTS.md rules and PLAN scan schema/readability sections still have the
  original wording. Statuses below describe the committed spec actually available at `afe482e`.
- Preserved pre-existing local documentation edits before rebasing in stash
  `1e1f4cf14ec88ec2ae7575a0fe9087c9a4a6954f`, named
  `pre-onboarding-rebase local documentation edits 2026-12-17`. Most match main's naming
  changes; the stash also retains the old root COLLABORATION.md and template handoff. Do not
  blindly reapply it over the current handoff. No pre-existing edits were discarded.

## Next step
- Stop after pushing the handoff update and marking PR #1 ready for review. Wait for the human
  to request review of Claude Code's M0 scaffold PR; do not implement M0 or start M6 now.
- For reviews, follow docs/COLLABORATION.md: run lint/tests, check every done-when item and
  hard rule, inspect conflict hot spots and documentation, then post one review comment with
  Blocking / Should fix / Nit findings and Approve or Request changes. Never push to the
  builder's branch. Pay attention to M1 scan schema and parsing, M2 transaction boundaries,
  and M3 generated API types because M6 depends on them.
- Build M6 on `codex/m6-scan-pipeline` only after M3 merges; it may run alongside M4–M5.
  Build M7 on `codex/m7-scan-ui` after both M5 and M6 merge. Review M8, then build M9 on
  `codex/m9-deploy` after M8 merges. Before code, present the milestone plan and wait for
  the human's "approved".

## Blocked on / questions for the human
- Naming — RESOLVED: main now consistently uses Claude Code, `claude/m<N>-<slug>`,
  `Agent: claude`, and `docs/handoff/claude.md`. Follow those identifiers; assignments and
  the other agent's handoff remain outside Codex's edit scope.
- M6 concern 1, manual correction versus the literal P0 wording — OPEN in fetched main:
  PLAN §9 explicitly allows typing sizes on
  amber/red cards and "Use this reading" on eligible amber cards, but the review rule calls
  any size reaching inventory from a non-clear detection P0. Before M6 implementation,
  clarify how reviewed human-entered values are distinguished from AI values without
  upgrading model readability. No rule change or implementation choice made here.
- M6 concern 2, atomic commit — OPEN in fetched main (AGENTS.md Conventions; PLAN §9 Flow):
  service functions still normally commit or raise, while scan commit must apply all
  accepted detections, events, and the scan status in one transaction. Review M2 for a reusable
  inventory operation that participates in the caller's transaction; avoid per-card commits.
  Concurrent scan commits, stale match_item_id values, and inventory edits during review also
  need explicit validation/locking. Repeat commit is already specified to return 409 without
  further mutations; "idempotent" in the M6 checklist must retain that behavior.
- M6 concern 3, readability edge cases — OPEN in fetched main (PLAN §9 Readability rules):
  specify precedence for contradictory model fields, what happens when
  only one dimension parses, and how whole-number rules apply when only one dimension is
  integral. General parsing rounds to sixteenths, so scan validation must inspect the original
  fraction/transcription before normalization. Confidence may downgrade, never establish clear.
- M6 concern 4, retake/lifecycle contract — OPEN in fetched main (PLAN §§5, 6, 9):
  the schema still has no per-detection processing/error state despite the
  retake endpoint requiring it. Define how concurrent retakes, edits, discard, commit, retries,
  and process restart interact; whether close-ups count toward the six-photo limit; and which
  photo anchors each bbox after a retake. Preserve the overview outline and use the close-up's
  coordinate space for its label crop. Background tasks are not durable across app restarts.
- M6 concern 5, duplicate/count semantics — OPEN in fetched main (PLAN §9):
  identical sizes/types can be different physical windows. The
  specified Reject default is a review hint, not evidence that an actual duplicate exists.
  Clarify null/empty label comparisons, detection quantity (not in the extraction schema),
  and quantity when merging into an existing stack. Photos never justify auto-removal.
- M6 concern 6, evaluation — OPEN as an execution dependency; requirements already specified
  in PLAN §9 Evaluation and M6's done-when checklist. No new resolution appears in fetched main.
  Obtain 15–30 private store photos with measured
  truth, including hard labels and close-ups, and 3–4 representative label formats. Keep them
  gitignored. Report all §9 metrics with zero clear-but-wrong on that set; mock tests cannot
  establish real accuracy. Confirm unit-size versus rough-opening conventions with the owners.

## Things the other agent should know
- The repo is our shared memory; record cross-agent API/service changes in DECISIONS.md under
  the relevant milestone and in your own handoff. The human approves implementation plans
  and merges PRs. Use agent-owned branches and the `Agent: codex` commit trailer here.
- Before opening/updating a PR, fetch and rebase on origin/main. After the parallel lane merges,
  rebase again. Reparent only our unapplied migration if needed (one head, no merge migration),
  regenerate API types and lock files, and keep both agents' route registrations alphabetical.
- This onboarding changes only this handoff file. Application lint/tests and 390px/1280px UI
  checks are not applicable: the starter repo has no application or executable checks yet.
  Validate the documentation diff with `git diff --check`.
