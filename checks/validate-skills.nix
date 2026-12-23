# Bundle contract check: every shipped skill carries the frontmatter Hermes'
# skill loader needs, every allowlisted shared skill actually arrived, and
# SOUL.md really is base + Hermes variant.
# Pepper-specific skill exclusions are also checked against its bundle output,
# as are the Splunk specialist bundle's SOUL addendum and vendored skill tree,
# and the smart-home skills of the Jarvis bundle.
{
  pkgs,
  bundle,
  donnaBundle,
  jarvisBundle,
  pepperBundle,
  pepperExcludedSkills,
  splunkBundle,
}:

let
  inherit (pkgs) lib;
  allowlist = import ../data/shared-skills-allowlist.nix;

  # A shared skill that silently fails to copy would leave the agent with no
  # skill at all — worse than the duplicate it replaced, and invisible, since
  # the loop above only checks whatever happens to be present.
  assertShared = lib.concatMapStrings (entry: ''
    [ -f "${bundle}/skills/${entry.target}/SKILL.md" ] || {
      echo "allowlisted shared skill missing from bundle: ${entry.target}"; fail=1; }
  '') allowlist;

  assertPepperExclusions = lib.concatMapStrings (target: ''
    [ -d "${bundle}/skills/${target}" ] || {
      echo "Hermes bundle unexpectedly lacks skill: ${target}"; fail=1; }
    [ -d "${donnaBundle}/skills/${target}" ] || {
      echo "Donna bundle unexpectedly lacks skill: ${target}"; fail=1; }
    [ ! -e "${pepperBundle}/skills/${target}" ] || {
      echo "excluded skill is present in Pepper bundle: ${target}"; fail=1; }
  '') pepperExcludedSkills;
in

pkgs.runCommand "validate-skills" { } ''
  fail=0

  skills=$(find ${bundle}/skills/dryvist -mindepth 1 -maxdepth 1 -type d)
  [ -n "$skills" ] || { echo "no skills in bundle"; exit 1; }

  for d in $skills; do
    s="$d/SKILL.md"
    [ -f "$s" ] || { echo "missing SKILL.md: $d"; fail=1; continue; }
    for field in name description; do
      grep -q "^$field:" "$s" || { echo "missing frontmatter '$field': $s"; fail=1; }
    done
    # `version` is matched at any indent, unlike name and description. Skills
    # authored in the plugin marketplace must satisfy the agentskills.io spec,
    # whose top-level key set is closed and excludes `version` — there it lives
    # under `metadata:`. Anchoring this to column 0 would reject the shared
    # skills for spelling their version the only way their own CI permits, and
    # the fix would be forking the file, which is what the allowlist exists to
    # prevent. What is being asserted is that a version is declared at all.
    grep -qE '^ *version:' "$s" || { echo "missing frontmatter 'version': $s"; fail=1; }
  done

  ${assertShared}
  ${assertPepperExclusions}

  [ -f "${bundle}/skills/dryvist/monitoring-first/SKILL.md" ] \
    || { echo "monitoring-first skill is missing from the Hermes bundle"; fail=1; }

  # A skill naming a helper script the bundle does not ship leaves the agent
  # following instructions it cannot run — silently, since nothing else here
  # reads a SKILL.md body. General on purpose: the failure class is "the prose
  # outlived the file", not any one skill.
  for s in $(find ${bundle}/skills -name SKILL.md); do
    for ref in $(grep -oE '(scripts|tests)/[A-Za-z0-9_./-]+\.py' "$s" | sort -u); do
      [ -f "$(dirname "$s")/$ref" ] || {
        echo "skill references a helper the bundle does not ship: $s -> $ref"; fail=1; }
    done
  done

  # SOUL sentinels: the shared base block and the Hermes surface variant.
  # Every bundle carrying the Hermes persona is asserted, the Splunk
  # specialist included: it differs from the base bundle only by the addendum
  # appended after the persona, so a composition that dropped the base or the
  # persona would otherwise ship looking correct.
  for soul in ${bundle} ${splunkBundle}; do
    grep -q 'autonomous engineering agent' "$soul/SOUL.md" || { echo "$soul/SOUL.md missing base"; fail=1; }
    grep -q '^## You are Hermes' "$soul/SOUL.md" || { echo "$soul/SOUL.md missing Hermes variant"; fail=1; }
    grep -qE '^Tools:$|Act through tools' "$soul/SOUL.md" || { echo "$soul/SOUL.md missing Hermes tool behavior"; fail=1; }
    grep -q '^Escalation routing:$' "$soul/SOUL.md" || { echo "$soul/SOUL.md missing escalation routing"; fail=1; }
    grep -q '^Model fabric:' "$soul/SOUL.md" || { echo "$soul/SOUL.md missing model fabric"; fail=1; }
    ! grep -q '^type: LLM Prompt' "$soul/SOUL.md" || { echo "$soul/SOUL.md leaked OKF frontmatter"; fail=1; }

    # Delegation doctrine sentinels. These exist because a stale ai-llm-prompts
    # pin fails silently: the build succeeds and ships a persona missing the
    # doctrine while still carrying the prose spend figure it replaced. Nothing
    # else in this check inspects SOUL.md content closely enough to notice.
    grep -q 'Delegate bounded work to the shared router' "$soul/SOUL.md" \
      || { echo "$soul/SOUL.md missing delegation doctrine (stale ai-llm-prompts pin?)"; fail=1; }

    # INVERTED 2026-08-02, and the inversion is the point. This gate used to
    # assert the persona states NO spend figure, on the premise that the router
    # enforced the cap. It does not: the LiteLLM proxy is deliberately
    # storage-less, spend metering needs a shared store it lacks, and one shared
    # credential serves every caller so there is nothing to meter per caller.
    #
    # With no enforcement anywhere, a figure in the persona is not redundant
    # prose — it is the ONLY control that exists, because the agent is the only
    # thing that can apply it. The old gate was therefore failing the build to
    # protect a claim that was false, and deleting the figure left the unattended
    # agent with no cap at all while telling it one was in force.
    #
    # So: require the figure, and require it to be marked self-enforced. If a
    # deployment ever does enforce spend, this assertion is what must be
    # revisited first.
    grep -qE '\$[0-9]+(\.[0-9]+)?/day' "$soul/SOUL.md" \
      || { echo "$soul/SOUL.md states no spend cap; nothing else enforces one"; fail=1; }
    grep -qE 'YOU enforce|self-enforced budget' "$soul/SOUL.md" \
      || { echo "$soul/SOUL.md's spend cap is not marked self-enforced"; fail=1; }
  done

  # The specialist bundle's two additions, each of which fails silently: the
  # addendum is appended to a SOUL.md that already satisfies every sentinel
  # above, and a vendored tree that did not arrive leaves a bundle that is
  # byte-identical to the plain Hermes one. The vendored tree is checked for
  # arrival only — its skills keep their upstream frontmatter contract, which
  # deliberately differs from the Hermes one asserted above.
  grep -q '^## Specialty' ${splunkBundle}/SOUL.md \
    || { echo "splunk specialist SOUL.md missing its specialty addendum"; fail=1; }
  grep -q '^Scope rule, which overrides' ${splunkBundle}/SOUL.md \
    || { echo "splunk specialist SOUL.md missing its scope rule"; fail=1; }

  splunkSkills=$(find ${splunkBundle}/skills/splunk -mindepth 2 -maxdepth 2 -name SKILL.md)
  [ -n "$splunkSkills" ] || { echo "no vendored Splunk skill arrived in the bundle"; fail=1; }

  # The smart-home skills are authored for Hermes, so each one must carry the
  # frontmatter the loader needs.
  for skill in christmas-lights device-care home-status printing-3d; do
    s="${jarvisBundle}/skills/smart-home/$skill/SKILL.md"
    [ -f "$s" ] || { echo "smart-home skill missing from the Jarvis bundle: $skill"; fail=1; continue; }
    for field in name description version; do
      grep -q "^$field:" "$s" || { echo "missing frontmatter '$field': $s"; fail=1; }
    done
  done

  [ "$fail" -eq 0 ] || exit 1
  touch $out
''
