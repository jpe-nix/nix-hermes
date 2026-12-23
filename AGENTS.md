---
skill-groups: [core, nix]
---

# nix-hermes — AI Agent Documentation

Builds `packages.<system>.hermes-bundle`: the static content tree (skills +
SOUL.md) the `hermes_agent` Ansible role (ansible-proxmox-ai) copies into
`$HERMES_HOME` at converge. This repo owns the CONTENT; the role owns all
deployment machinery (systemd, cron fleet, watchdog, config.yaml, secrets).

## Layout

| Path                               | Role                                                                         |
| ---------------------------------- | ---------------------------------------------------------------------------- |
| `data/skills/dryvist/<skill>/`     | Hermes-specific skills (SKILL.md + scripts + tests)                          |
| `data/smart-home/skills/<skill>/`  | Smart-home skills, shipped only in the Jarvis bundle                         |
| `data/shared-skills-allowlist.nix` | Opt-in gate for reviewed workstation skills, one entry each                  |
| `data/context-limits.json`         | Fleet context defaults, copied to each bundle                                |
| `data/soul/profiles/`              | Profile addenda composed by the consuming role                               |
| `lib/bundle.nix`                   | Composes SOUL from the locked `ai-llm-prompts` base and Hermes prompt bodies |
| `checks/validate-skills.nix`       | Frontmatter + SOUL sentinel contract check                                   |
| `checks/context-budget.nix`        | Serving-tokenizer budget gate for base and composed profile SOUL files       |

## Rules

- Shared base and named-agent SOUL prompts are NEVER vendored here. They are
  read from the immutable `ai-llm-prompts` input with OKF frontmatter
  stripped at build time. This repository owns Hermes skills and the profile
  addenda under `data/soul/profiles/`.
- SOUL.md contains only the shared base and named persona. The four
  always-on workstation rules are copied unchanged under
  `$out/rules/always-on/` for read-by-path access.
- Always-on context budgets: `data/context-limits.json`; the `checks/context-budget.nix` gate uses Qwen's serving tokenizer. Never raise one to fit content.
- Locally authored `data/skills/dryvist/` skills must keep `name:`,
  `description:`, `version:`, and the `metadata.hermes` block Hermes uses.
  Allowlisted upstream skills are delivered byte-for-byte under their own
  upstream contract.
- Consumers pin release tags. Content changes here reach the agent only after
  a release + a pin bump in `ansible-proxmox-ai` (the `hermes_agent` role lives
  there, not in `ansible-proxmox-apps`).
- Git-flow: default branch `develop`; merges to `main` release via
  release-please.
- Owned dryvist flake inputs name a floating major tag in the URL
  (`github:dryvist/<repo>?ref=vN`). `flake.lock` holds the exact revision, and
  a bump is a pull request.
  Renovate lock-file maintenance is the single writer of `flake.lock`. A `flake.nix`
  change needs a matching `nix flake lock`; the Lock Consistency CI job enforces
  that, because `nix flake check` may rewrite a stale lock and exit 0.

## Hermes runtime behavior (non-obvious)

- **Memory is a frozen snapshot.** Memory written during a session does not
  appear in the system prompt until the _next_ session starts. `MEMORY.md` is
  bounded (~2,200 chars); the agent consolidates it when full.
- **Cron jobs run in a fresh session** with no memory of prior runs. The
  prompt must be fully self-contained. Temporal filtering ("past 24 hours")
  is the official guide's only anti-repetition answer and is not sufficient
  for a recurring report that must never repeat itself — such a job must
  explicitly recall a named memory key at start and save updated state at end.
- **Kanban is for discrete tasks; cron is for repetitive scheduled work.** A
  recurring job on the kanban board accumulates cards indefinitely.
- **Kanban idempotency-key trap**: `hermes kanban create --idempotency-key`
  dedups against `status != 'archived'`. `hermes kanban complete` sets status
  to `done`, not `archived` — there is no auto-archive and no `--archive`
  flag. A stable key therefore matches the completed row forever (job runs
  once, then silently stops); a key that varies per fire accumulates cards
  unbounded. Neither is safe without explicit archiving.
- `hermes cron create` has no kanban action — payload is a prompt (LLM run)
  or `--script <path under ~/.hermes/scripts/>` (with `--no-agent` the
  script's stdout IS the delivered output).
- Prompt-cache stability is a real cost lever: an explicit `/model` switch,
  provider fallback, or credential rotation forces a full re-read at full
  price.
- Security: never set `GATEWAY_ALLOW_ALL_USERS=true` on a bot with terminal
  access — use platform allowlists or DM pairing. A container backend skips
  dangerous-command checks; the container is the security boundary instead.
- Anything not covered here: <https://hermes-agent.nousresearch.com/docs/guides/tips>.

## Verification

```sh
nix flake check
nix build .#hermes-bundle && find result -type f
```
