## Milestone
M<N> — <name>. Builder: <claude|codex>. Reviewer: <codex|claude>.

## What changed
- 

## How to verify
1. 

## Done-when checklist (copy each item from docs/PLAN.md for this milestone)
- [ ] 

## Test results
```
<paste the summary lines from `make lint` and `make test`>
```

## Hard rules check (AGENTS.md)
- [ ] Sizes are integer sixteenths; parsing/formatting only in `dimensions.py`
- [ ] Inventory changes only via `services/inventory.py`, each with an event row
- [ ] AI output reaches inventory only through scan commit
- [ ] Only `clear` detections prefill sizes; readability rules only downgrade
- [ ] Schema changes are migrations that downgrade; one Alembic head after rebase
- [ ] Generated API types regenerated, not hand-edited
- [ ] No new dependencies beyond AGENTS.md (or listed and approved below)
- [ ] No secrets or real store photos committed

## Decisions recorded
Links or IDs from docs/DECISIONS.md, or "none".

## Known gaps
- 
