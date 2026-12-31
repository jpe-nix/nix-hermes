# nix-hermes

Shared content bundle (skills, plugins, and SOUL persona) for the Hermes
autonomous agent, built with Nix from the same sources the rest of the AI
config ecosystem uses.

[![CI](https://github.com/dryvist/nix-hermes/actions/workflows/ci.yml/badge.svg)](https://github.com/dryvist/nix-hermes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Installation

No installation. Consumers build the bundle straight from the flake:

```sh
nix build "github:dryvist/nix-hermes?ref=vN#hermes-bundle"
```

The result is a static tree an Ansible role (or anything else) copies verbatim
into the agent's home:

```text
result/
├── skills/dryvist/<skill>/   # SKILL.md + scripts/ + tests/ per skill
├── plugins/<plugin>/         # plugin.yaml + Python plugin code
├── SOUL.md                   # shared autonomous base + Hermes variant
├── limits.json               # fleet context defaults
└── soul/profiles/            # profile addenda
```

The `dryvist-guardrails` plugin blocks Home Assistant service calls outside
`notify` and selected GitHub write commands when
`DRYVIST_GUARDRAILS_GITHUB_READONLY` is enabled. A job scheduled in a chat takes a
prompt, a schedule and a page address, runs with the scheduled tool list and
reports to that chat. In Slack only a listed person can schedule. Such jobs
carry the name prefix `chat:`, and jobs declared in code can't be changed or
removed from a chat. A scheduled job named in
`DRYVIST_GUARDRAILS_A2A_INBOX_JOBS` (comma separated) may use A2A only to send
to the create-only `vikunja-clerk-inbox` peer, and may not use the kanban or delegation tools.
The `youtrack-tools` plugin provides deterministic issue paging, checked batch creation, and issue-link management.

The `curtain-tools` plugin turns a text drawing into GIFs for a 20 by 26 curtain
light. It writes only into its own folder under the Hermes image cache.

The `clerk-envelope-guard` plugin ensures clerk replies follow the JSON
envelope contract. It uses Hermes' `transform_llm_output` hook, whose return
value becomes the reply on the A2A and gateway path in the pinned upstream
[`v0.23.5` implementation](https://github.com/NousResearch/hermes-agent/blob/v0.23.5/agent/turn_finalizer.py#L553-L559).
A valid envelope in the whole reply or a single fenced `json` block is left
untransformed; otherwise, a valid envelope on the last non-empty line is
salvaged. Invalid replies become an
`agent_stopped` error envelope.

It also records the tool calls of each turn (`pre_llm_call`, `post_tool_call`)
and checks an `ok` reply against them. The reply becomes an `unbacked_reply`
error when it reports a write and no write tool succeeded, when it names an id
that is in neither the request, the conversation nor a tool call, or when a
first turn reports records or a search without any tool result. Without a successful write,
`readback` is null and an outcome that uses a word such as "created" says that
no write succeeded. Two or more clauses in a row copied from a tool result
describe the record and count as no claim. The hook holds the stream, so a reply never leaves before
the check, and a failed check withholds it.

The plugin applies only to profiles where it
is installed. The deploying Ansible role installs plugins per profile home;
wiring this plugin into deployments is out of scope here.

The `cron-evidence-guard` plugin checks only jobs named in
`plugins.entries.cron-evidence-guard.settings.jobs`. With `evidence: save`,
a work claim needs a change from `write_file`, `patch`, or `memory`. A refused
save fails a run without any other save, even when the reply is `[SILENT]`.
`evidence: report` and `[SILENT]` need a successful source call.
`sources` lists tool names or `fnmatch` patterns and defaults to all tools
except discovery tools. Set `silent: false` to reject `[SILENT]`. Keep this
guard and `clerk-envelope-guard` on separate profiles. Hermes uses the first
rewrite, so a clerk envelope can hide `[CRON_FAILURE]`.

## Usage

- `nix build .#hermes-bundle` — build the bundle locally.
- `nix build .#splunk-specialist-bundle` — the default bundle plus the
  official Splunk agent skills under `skills/splunk/`, and a Splunk and Cribl
  specialty addendum plus `data/soul/insiders-splunk-secrets.md` appended to
  its `SOUL.md`.
- `nix build .#jarvis-bundle` — the Jarvis persona and the shared skills.
- `nix flake check` — build + validate every skill's frontmatter and the
  SOUL.md composition, serving-tokenizer context budgets, skill tests, and
  plugin tests.

`SOUL.md` is composed at build time from the shared autonomous base and Hermes
surface in the immutable `ai-llm-prompts` flake input. The bundle strips OKF
frontmatter before delivery. Most skills are owned under `data/skills/dryvist/`;
the rest arrive through the allowlist below. Profile addenda are vendored under
`data/soul/profiles/` and shipped under `soul/profiles/`; the consuming role
composes each with `SOUL.md` and `kanban-lifecycle.md`. Fleet context limits
are defined once in `data/context-limits.json`, copied to `limits.json`, and
enforced against the pinned serving tokenizer by `checks/context-budget.nix`.

## Build a bundle from another flake

`mkBundle` — the builder every package in this flake is made with — is
exported through `legacyPackages`, so a consuming flake can build its own
bundle instead of copying the builder. In the consuming flake, where
`nix-hermes` is the input name for this repository:

```nix
packages.${system}.my-agent-bundle =
  nix-hermes.legacyPackages.${system}.mkBundle "hermes" [ ] {
    soulAddendum = ./SOUL.md;
    extraProfiles = ./profiles;
  };
```

`soulAddendum` is appended to the composed `SOUL.md`; `extraProfiles` is
copied over the default `soul/profiles/` addenda, which stay.

## Sharing skills authored elsewhere

`data/shared-skills-allowlist.nix` is the explicit, human-reviewed gate for
pulling in a skill this repository does not author. Hermes runs unattended with
standing credentials, so each entry is reviewed before it enters and the review
is recorded in that file. The official Browser Use CLI skill is delivered at
`skills/browser-use/` without a Hermes-specific fork; locally authored skills
remain under `skills/dryvist/`.

It currently carries `delegate-to-router` and `openrouter-models`, authored in
the `ai-delegation` plugin of the `claude-code-plugins` marketplace and locked
as a non-flake input. Those two are shared rather than copied because their
behavior has to be identical here and on the workstation CLIs — they govern
spend and egress, and two copies would drift on exactly those rules while the
holder of the stale one had no way to notice.

Delivery is byte-for-byte, and `lib/bundle.nix` refuses an entry that would land
on a path `data/skills/` already occupies: adopting a shared skill means
deleting the local copy in the same change, which is the only reason to adopt
one. `checks/validate-skills.nix` then asserts each allowlisted skill actually
arrived, because a copy that silently failed would leave the agent with no skill
at all.

## Consumers

Anything that can run `nix build` and copy files. Consumers pin a release tag
(e.g. `github:dryvist/nix-hermes/v1.0.0#hermes-bundle`) and bump it
deliberately.

## Contributing

Conventional Commits; PRs target `develop` (git-flow). Every merge to `main`
releases via release-please.

## License

MIT — see [LICENSE](LICENSE).

---

More documentation: <https://docs.jacobpevans.com>
