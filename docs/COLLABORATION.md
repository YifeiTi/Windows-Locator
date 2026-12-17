# Collaboration: Claude Code and Codex on one repo

Two agents build Window Locator. One builds each milestone and the other reviews it, as set in
`docs/ASSIGNMENTS.md`. Neither can see the other's chats, so the repo is their shared memory:
AGENTS.md (rules; Codex reads it directly and Claude Code reads it through CLAUDE.md), PLAN.md (spec), DECISIONS.md (choices made along
the way), and one handoff file per agent. The human gives every "approved" and does every merge.

## One-time setup (human)

1. Create a private GitHub repo, put the starter files in it, commit, and push. (Done.)
2. **Claude Code:** start a Claude Code session in the Claude desktop app on
   `C:\dev\WindowLocator`, or run `claude` in that folder. It reads `CLAUDE.md`, whose one line
   imports AGENTS.md, so both agents follow the same rules file. To check, ask it which
   instruction files it loaded.
3. **Codex** can run in two places, and you can use both:
   - Locally, in the Codex app or CLI on this computer, working in its own clone
     (`C:\dev\WindowLocator-codex`, see step 4). Needed for direct consults.
   - In the cloud: connect GitHub in Codex settings and add the repo. Create a cloud environment;
     leave its setup script empty until M0 merges, then set it to `bash scripts/agent_setup.sh`.
     Turn on Code review for the repo, with automatic reviews, so every PR gets checked against
     the Code Review Rules in AGENTS.md.
4. Give each local agent its own clone and its own `.env` with different `DB_PORT`, `API_PORT`,
   `WEB_PORT`, and `COMPOSE_PROJECT_NAME`. Two agents in one working directory will overwrite
   each other's uncommitted work.
5. Install and log in to the GitHub CLI (`gh auth login`) so both agents can open PRs and post
   review comments.
6. After M0 merges, protect `main`: require a pull request and require the CI checks to pass.

## The loop for each milestone

1. **Builder starts.** Paste prompt 3 into the builder agent. It replies with a plan. Read it
   and reply "approved" (or ask for changes).
2. **Builder finishes.** It rebases on `main`, opens a PR from the template, updates its
   handoff file, and records decisions.
3. **Review, in two passes.**
   - Codex's automatic GitHub review posts high-priority (P0/P1) findings using the Code Review
     Rules in AGENTS.md. This happens on every PR, including Codex's own.
   - The assigned reviewer agent runs prompt 4: it runs the tests and checks every "Done when"
     item and Hard rule, then posts Blocking / Should fix / Nit findings on the PR.
4. **Builder fixes.** Paste prompt 5 into the builder. Disagreements get a reply on the PR with
   the reason; you decide, and the builder records your decision.
5. **You merge.** Squash-merge once the reviewer approves and CI is green. Delete the branch.

## Direct consults between the agents

The PR loop is the backbone. On top of it, when both agents run on this computer, the builder
can ask the other agent a question directly: it runs the other agent's command-line tool in its
own terminal and reads the answer. Each round is a separate call that rereads the whole
exchange from files, so it's a real back-and-forth without depending on either tool's session
history. The consulted agent runs in the asker's folder, so it sees the asker's uncommitted work
and loads the project's instruction files from there.

Good uses: a second opinion on a milestone plan before you approve it, and a quick look at
uncommitted work before a PR. Not for: settling scope or decisions without you.

**Setup (once).** Install and log in to both command-line tools: the Codex CLI
(`npm install -g @openai/codex`, then `codex login`) and the Claude Code CLI (install steps:
https://docs.claude.com/en/docs/claude-code/overview; check with `claude --version`). Then check
that each answers from the other's folder:
```powershell
cd C:\dev\WindowLocator
codex exec "Reply with the project name from AGENTS.md. Don't modify any files."
cd C:\dev\WindowLocator-codex
claude -p --permission-mode plan "Reply with the project name from AGENTS.md. Don't modify any files."
```

**How a consult works.** The asking agent writes its question to `.consult/<topic>/q1.md` in its
own folder (for example `.consult/m3-plan/q1.md`), runs the command below, and saves the reply as
`a1.md` next to it. Round 2 adds `q2.md` and runs the same command again, and so on, up to 3
rounds. Both tools print only the final answer, and both commands work the same in PowerShell
and Git Bash.

Claude Code asking Codex (run from `C:\dev\WindowLocator`). `codex exec` runs read-only by
default:
```
codex exec "Read the files in .consult/<topic>/ in order (q1, a1, q2, ...) and answer the latest question. This is a read-only consult: don't modify any files."
```

Codex asking Claude Code (run from `C:\dev\WindowLocator-codex`). Plan mode lets Claude Code read
and analyze but not edit:
```
claude -p --permission-mode plan "Read the files in .consult/<topic>/ in order (q1, a1, q2, ...) and answer the latest question. This is a read-only consult: don't modify any files."
```

Practical notes:
- The first time an agent runs the other's tool, it asks your permission. Approve it. Codex may
  also ask because `claude` needs internet access from inside its sandbox.
- A consult can take several minutes. Prompt 8 tells the asking agent to allow up to 10.
- The rules (consulted agent is read-only, at most 3 rounds, outcome written down where you'll
  see it, never a substitute for the PR review) are in AGENTS.md under "Direct consults".

## The parallel window: M4–M5 alongside M6

After M3 merges, Claude builds M4 then M5 (lane A) while Codex builds M6 (lane B).

- Each lane rebases on `main` before every PR and after the other lane merges.
- Whoever merges first wins. The other lane rebases and adapts.
- Don't change code the other lane depends on beyond what your milestone needs. If you must
  change a shared API or service, record it in DECISIONS.md and put it under "Things the other
  agent should know" in your handoff file.
- M7 waits until both lanes have merged.

## Conflict hot spots

| Where | How to resolve |
|---|---|
| Alembic migrations | After rebasing, run `alembic heads`. If there is more than one head, change your own new migration's `down_revision` to the head that came from `main`, then rerun the upgrade and downgrade tests. Never create merge migrations. Never edit a migration that's already on `main`. |
| `frontend/src/api/` generated types | Take `main`'s version, then rerun `npm run gen:api` against your branch's backend. Never merge by hand. |
| `package-lock.json`, Python lock file | Take `main`'s version, then reinstall the dependencies your branch added so the lock file regenerates. |
| Router registration in `backend/app/main.py`, the frontend route list | Keep both sides. Routers and routes are one per line in alphabetical order, so merges stay trivial. |
| `docs/DECISIONS.md` | Add only under your milestone's heading. |
| `docs/handoff/*.md` | Edit only your own file. |
| `docs/ASSIGNMENTS.md` | Agents never edit it. |

## Prompts

Replace anything in angle brackets.

### 1. Claude Code, first session ever
```
I'm building "Window Locator," a web app for my parents' window store. Two AI agents work on
this repo: you (Claude Code) and Codex. You can't see each other's chats; the repo is the shared
memory.

Read these completely before doing anything: AGENTS.md, docs/PLAN.md, docs/COLLABORATION.md,
docs/ASSIGNMENTS.md, docs/DECISIONS.md, and both files in docs/handoff/. They are the source of
truth. If anything I ask conflicts with them, stop and ask me instead of guessing.

What the app does:
1. Shows the store's floor plan as a tappable map; tapping a storage location lists the windows there.
2. Searches by size (e.g. "35 1/2 x 59 1/2"), brand, type, or customer/job reference, and
   highlights matching locations on the map.
3. Lets staff photograph windows at a location. An AI reads the size labels, flags any it can't
   read reliably (blurry, glare, covered, cut off), and a person confirms before inventory updates.
It must work well on phones and on a computer.

The rules I care most about (details in AGENTS.md "Hard rules" and PLAN.md §9):
- Window sizes are integer sixteenths of an inch, never floats; all size parsing and formatting
  lives in backend/app/services/dimensions.py.
- AI output never writes to inventory directly. Only the scan commit endpoint, using detections
  a person reviewed, changes inventory.
- Every detection gets a readability rating (clear, uncertain, unreadable, no_label_visible).
  The server may only downgrade the AI's rating. Only "clear" detections get prefilled sizes.
- Every inventory change goes through services/inventory.py and writes an inventory_events row.

Per docs/ASSIGNMENTS.md you are the builder for M0 on branch claude/m0-scaffold, and Codex
reviews your PRs.

I'm on Windows with PowerShell. Your M0 plan must make sure I can run the dev server and the
tests from PowerShell, and tell me exactly what to install.

First, summarize your understanding of the project and of how you and Codex work together in
6 bullet points or fewer. Then give me your plan for Milestone M0 only, and wait for "approved".
```

### 2. Codex, first session ever
```
I'm building "Window Locator," a web app for my parents' window store. Two AI agents work on
this repo: you (Codex) and Claude Code. You can't see each other's chats; the repo is the shared
memory.

Read these completely: AGENTS.md, docs/PLAN.md, docs/COLLABORATION.md, docs/ASSIGNMENTS.md,
docs/DECISIONS.md, and both files in docs/handoff/. They are the source of truth.

Per docs/ASSIGNMENTS.md you review Claude's PRs for M0–M5 and build M6, M7, and M9. Pay
particular attention to PLAN.md §9 (the AI scan pipeline and readability rules), since you
build it in M6 and review everything it depends on before then.

Don't write any code in this session. Reply with: your understanding of the project and of
how you and Claude Code work together, in 6 bullet points or fewer; your assignments; and anything
in the spec you think is ambiguous or risky for M6. Then update docs/handoff/codex.md on a
branch named codex/m0-onboarding, open a PR, and stop.
```

### 3. Builder: start a milestone
```
Start of session. Follow the "At the start of every session" steps in AGENTS.md.
You are the builder for M<N> on branch <claude|codex>/m<N>-<slug> per docs/ASSIGNMENTS.md.
Create the branch from the latest origin/main. Implement M<N> from docs/PLAN.md only,
following AGENTS.md. Reply with your plan first and wait for "approved".
When done: rebase on origin/main, resolve hot spots per docs/COLLABORATION.md, open a PR using
the template, record decisions, update your handoff file, and push.
```

### 4. Reviewer: review a PR
```
Start of session. Follow the "At the start of every session" steps in AGENTS.md.
Review PR #<number> (branch <branch>) for Milestone M<N>. You are the reviewer. Do not push
commits to this branch.
1. Check out the branch and run `make lint` and `make test`. Report the results.
2. For every "Done when" item of M<N> in docs/PLAN.md, say met, not met, or can't verify, with
   evidence (file and line, test name, or command output).
3. Check the diff against every Hard rule and every Code Review Rule in AGENTS.md.
4. Check the conflict hot spots in docs/COLLABORATION.md (one Alembic head, regenerated API
   types, lock files).
5. Check that decisions are recorded and the builder's handoff file is current.
Write findings as Blocking, Should fix, and Nit, each with file:line and a suggested fix. Post
them as one PR comment with `gh pr comment <number>`, ending with "Approve" or "Request
changes". If gh isn't available, print the comment for me to paste. Don't commit anything;
the PR comment is the record of this review.
```

### 5. Builder: address a review
```
The review for PR #<number> is in its comments, from both the automatic review and the
reviewer agent. Fix every Blocking item and every Should fix item you agree with. For any you
disagree with, reply on the PR with your reasoning instead of changing code. Don't expand the
milestone's scope. Rerun `make lint` and `make test`, push, reply on the PR with what you
changed, and update your handoff file.
```

### 6. Any agent: end a session early
```
We're stopping for now. Commit your work in progress on your branch (a wip: commit is fine)
and push. Update your handoff file so a fresh session with no chat history can pick up
exactly where you left off: current state, next step, open questions, and anything the other
agent should know. Record any decisions. Then stop.
```

### 7. Any agent: resume after a break or in a fresh chat
```
Start of session. Follow the "At the start of every session" steps in AGENTS.md, then tell me
in 3 bullet points or fewer where things stand for you and what you'll do next. Wait for
"approved" before changing anything.
```

### 8. Builder: consult the other agent before sending a plan
```
Before you send me your plan for M<N>, consult the other agent following "Direct consults" in
AGENTS.md and docs/COLLABORATION.md, using the topic folder .consult/m<N>-plan/. In q1.md,
include your draft plan and ask it to check the plan against M<N> in docs/PLAN.md, the Hard
rules, and anything its own later milestones depend on (see docs/ASSIGNMENTS.md). Ask for
problems as Blocking or Should fix, with PLAN.md section references. Allow up to 10 minutes for
the command. Revise your plan, and use follow-up rounds only for points you disagree on, up to
3 rounds total. Then send me the revised plan with a short "Consult" section: what was flagged,
what you changed, and anything you still disagree on. Wait for "approved".
```
