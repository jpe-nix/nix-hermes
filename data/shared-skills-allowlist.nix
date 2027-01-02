# Allowlist for sharing skills authored OUTSIDE this repository into the
# Hermes bundle. Hermes runs unattended with standing credentials, so every
# shared skill needs a human safety review before it enters — a workstation
# skill's assumptions (interactive user, reversible actions, no autonomous
# cron context) do not transfer for free.
#
# Entry shape:
#   { input  = "<flake input holding the skill>";
#     skill  = "<directory path within that input>";
#     target = "<path under the bundle's skills/ root>"; }
#
# `target` is explicit rather than derived so a skill's delivered path can be
# held stable while its upstream location moves. That matters here: the Hermes
# persona names `dryvist/openrouter-models`, so the delivered path must keep
# that spelling even though the source directory is not namespaced.
#
# lib/bundle.nix copies each selected entry after the local data/skills tree
# and fails if an entry would land on a path that tree already occupies —
# adopting a shared skill therefore requires deleting the local copy in the
# same change, which is the point: the only reason to adopt one is to stop
# maintaining two.
#
# No frontmatter translation step exists, and none may be added: a skill is
# delivered byte-for-byte or not at all, because a file patched in transit is a
# second version of itself that no reader of the upstream copy can see. Locally
# authored dryvist skills carry the Hermes metadata contract. Imported skills
# retain their upstream contract and are checked separately for arrival.
#
# Their version sits under `metadata:`, not at the top level, and that is not a
# stylistic difference. claude-code-plugins validates every SKILL.md against the
# agentskills.io spec, whose top-level key set is closed — `version` and `author`
# are rejected there, and `metadata` is the sanctioned place for both. Since the
# marketplace holds the only authored copy, its spec wins, and
# checks/validate-skills.nix accepts a version at either depth. Do not "fix" the
# upstream file to match the older local convention; that reintroduces the fork
# this allowlist exists to end.
#
# ---------------------------------------------------------------------------
# Review record
#
# local-subagents and fast-subagent hold no provider key. The router endpoint and
# bearer come from the environment at call time, and the helper script passes the
# bearer on curl's command line. Every call has a timeout, no refusal authorizes
# a provider key, and they name no model id or host; the router may answer from
# its own fallback. The helper waits once on Retry-After, exits non-zero on every
# refusal and keeps no prompt, except with --save-chain, where a failed save can
# also leave its temporary file.
#
# The two Dryvist marketplace entries described below were reviewed for an
# unattended agent holding standing credentials.
# They are advisory: they describe how to choose and call a model the router
# already serves this agent, and grant no capability it does not already have.
# Specifically checked:
#
#   - Neither instructs the agent to acquire, read, or store a credential. Both
#     state the opposite — the agent never holds a provider key, and a router
#     failure is never answered by reaching for one.
#   - Spend is NOT bounded by the router — the proxy is storage-less and one
#     credential serves every caller, so there is nothing to meter per caller.
#     Both skills say so plainly and name the daily figure the agent must apply
#     itself, which is the only control that exists. This is the weakest point
#     of the pair and the reason the SOUL spend sentinel was inverted: an
#     unattended loop is exactly where self-enforcement fails silently. Revisit
#     it the moment router-side metering becomes real.
#   - Egress is constrained: free-tier endpoints log prompt content, so both
#     skills forbid sending secrets, infrastructure topology, or personal data
#     through them. That rule matters more unattended than interactively.
#   - Every delegated call is bounded by an explicit timeout, and no failure
#     path permits a silent fallback — which is what keeps an unattended run
#     from absorbing unbounded work without saying so.
#   - Neither embeds a model name, so neither can drift from the router's
#     served inventory the way the local copy deleted alongside this had.
#
# github-code-search was reviewed separately, and its risk shape is different
# from the delegation pair: it is the only shared skill that sends anything off
# the estate. Specifically checked:
#
#   - It is read-only and keyless. grep.app's MCP server is public and stateless
#     and exposes exactly one tool, `searchGitHub`; there is no account, no
#     token, and nothing for the agent to acquire or store. The skill grants no
#     capability beyond searching public source code — every result is already
#     world-readable on GitHub.
#   - It cannot write anywhere. Nothing in it creates an issue, a PR, a comment,
#     or a file; the output is search hits the agent reads.
#   - THE WEAK POINT, and the reason this entry exists as its own record: the
#     query string leaves the estate. grep.app receives it verbatim, and unlike
#     the workstation there is no human watching the query an unattended run
#     composes. The skill states the rule inline — never search for a hostname,
#     credential, internal path, or customer name — but that rule is enforced
#     only by the agent reading it, exactly like the spend figure above. It is
#     the same class of self-enforced control and fails the same way: silently.
#     Revisit if outbound egress ever gets a policy layer that could enforce it.
#   - A stated query rule is not the same as a redaction step, and none exists.
#     Nothing here scrubs a query before it is sent. Adding one would be the
#     real fix; it is not in this change, and that is a known gap, not an
#     oversight.
#   - It embeds no model name and reaches no router, so it cannot drift with the
#     served inventory.
#
# Browser Use was reviewed separately. It gives Hermes terminal-driven browser
# navigation using the existing loopback-only Chromium CDP endpoint; it does
# not grant a cloud Browser Use account or a new credential. Hermes already
# has terminal access, and the deployment verification proves only public
# documentation retrieval. Any authenticated browsing remains an explicit
# task-level decision under the existing Hermes credential policy.
#
# openbao-secrets was reviewed separately. It is instructional only — how to
# pick a secret's store tier, prefer an engine-minted ephemeral credential
# over a static one, and read through the pre-authorized ambient tier while
# write/apply stays behind a human-gated wrapped secret_id. Specifically
# checked:
#
#   - It grants no capability Hermes does not already have: reading a secret
#     Hermes' own ambient AppRole is already entitled to was already possible
#     without this skill; the skill only states the correct order of
#     operations (mint over store, engine over KV) rather than opening a new
#     door.
#   - It never instructs storing, printing, or exporting a credential outside
#     the one process that needs it, and explicitly names write/apply as
#     human-gated — an unattended agent cannot self-authorize past that gate
#     by reading this skill.
#   - It embeds no host, credential, or model name, so it cannot drift or
#     leak topology on its own.
#
# to-tickets was reviewed separately, at v1.3.2. It is instructional only: how
# to cut one large task into small ones with blocking links. It carries no
# script, credential, host or model name and sends nothing anywhere itself. It
# asks a person to approve the breakdown; the scheduled job that attaches it
# states the written rules that take that place.
#
# The five skills for the areas of the coding loop were each read whole on
# 2027-01-02. They are text without a script, and they do nothing by themselves.
# Our own rules win where an example differs:
#
#   - github-actions-hardening (github/awesome-copilot a76e5d4, MIT): reviews
#     and writes workflows; their write tokens and OIDC rights act when they run.
#   - terraform-style-guide (hashicorp/agent-skills 5e30fa5, MPL-2.0): the
#     maker's style rules; `fmt -recursive` rewrites the whole tree. SECURITY.md
#     has an example that allows every Vault role; name the roles instead.
#     terraform-test is left out, because its tests create real resources.
#   - nix-workflow (olafkfreund/nix-skills f5c8e8b, MIT): asks before changes to
#     Nix settings or the system. `nix build`, `develop` and `run` run a
#     project's code, so use them only on trusted sources. It searches public
#     issues for an error text; take private names out first.
#   - promql (grafana/skills dabe5c7, Apache-2.0): query patterns. Its examples
#     can change a panel, load recording rules that run and store data from then
#     on, drop a label at scrape time and take a token on the curl command line.
#   - field-extraction-and-cim-mapping (splunk/splunk-agent-skills 0b73ff9,
#     Apache-2.0): drafts search-time configuration from public web docs; it
#     deploys nothing. The Splunk bundle vendors it too, so it excludes this one.
# ---------------------------------------------------------------------------
[
  {
    input = "claude-code-plugins";
    skill = "ai-delegation/skills/local-subagents";
    target = "dryvist/local-subagents";
  }
  {
    input = "claude-code-plugins";
    skill = "ai-delegation/skills/fast-subagent";
    target = "dryvist/fast-subagent";
  }
  {
    input = "claude-code-plugins";
    skill = "ai-delegation/skills/openrouter-models";
    target = "dryvist/openrouter-models";
  }
  {
    # Literal code search over public GitHub, so the agent can find how a
    # problem was already solved before proposing custom code. Namespaced under
    # dryvist/ because it is authored in the marketplace alongside the pair
    # above, not vendored from a third party.
    input = "claude-code-plugins";
    skill = "github-workflows/skills/github-code-search";
    target = "dryvist/github-code-search";
  }
  {
    input = "claude-code-plugins";
    skill = "openbao/skills/openbao-secrets";
    target = "dryvist/openbao-secrets";
  }
  {
    input = "claude-code-plugins";
    skill = "homelab-ops/skills/monitoring-first";
    target = "dryvist/monitoring-first";
  }
  {
    # Weekly voice-style learning. Authored in JacobPEvans/jpe-ai-voice and
    # namespaced under dryvist/ like the marketplace skills. Its Splunk and
    # GitHub PR credentials arrive only through the cron job's gated env, never
    # through this skill.
    input = "jpe-ai-voice";
    skill = "skills/voice-learn";
    target = "dryvist/voice-learn";
  }
  {
    # Browser Use's official CLI skill. It has no Hermes-specific frontmatter,
    # so it intentionally lives outside dryvist/ and is copied verbatim.
    input = "browser-use";
    skill = "skills/browser-use";
    target = "browser-use";
  }
  {
    # Delivered under its author's name, like the Browser Use skill.
    input = "mattpocock-skills";
    skill = "skills/engineering/to-tickets";
    target = "mattpocock/to-tickets";
  }
  {
    input = "awesome-copilot";
    skill = "skills/github-actions-hardening";
    target = "github/github-actions-hardening";
  }
  {
    input = "hashicorp-agent-skills";
    skill = "plugins/terraform/skills/terraform-style-guide";
    target = "hashicorp/terraform-style-guide";
  }
  {
    input = "olafkfreund-nix-skills";
    skill = "skills/nix-workflow";
    target = "olafkfreund/nix-workflow";
  }
  {
    input = "grafana-skills";
    skill = "skills/grafana-core/promql";
    target = "grafana/promql";
  }
  {
    input = "splunk-agent-skills";
    skill = "skills/field-extraction-and-cim-mapping";
    target = "splunk/field-extraction-and-cim-mapping";
  }
]
