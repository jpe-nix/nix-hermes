# The agent bundle derivation: everything the Ansible hermes_agent role copies
# verbatim into $HERMES_HOME. Layout:
#   result/skills/dryvist/<skill>/...   agent skills (SKILL.md + scripts/tests)
#   result/plugins/<plugin>/...          Hermes plugins (plugin.yaml + Python)
#   result/SOUL.md                      shared base + named agent persona
#   result/limits.json                  fleet context limits
#   result/soul/profiles/*.md           profile addenda
#   result/rules/always-on/*.md          always-on rules read by path
#   result/rules/on-demand/...          rule tier read by path, not delivered
#
# SOUL.md is composed fresh from the locked ai-llm-prompts catalog's
# autonomous-base.md and the named agent's surface. OKF frontmatter is stripped
# before delivery; prompt ownership never drifts back into this repo. The four
# always-on workstation rules stay owned by ai-assistant-instructions and are
# copied unchanged under rules/always-on for read-by-path access.
#
# Skills come from two places. Most are authored here under data/skills. Skills
# every harness needs — identical behavior for this agent and for the
# workstation CLIs — are authored once in the claude-code-plugins marketplace
# and enter through data/shared-skills-allowlist.nix, which carries the human
# safety review each one required.
{
  pkgs,
  ai-llm-prompts,
  browser-use,
  claude-code-plugins,
  ai-assistant-instructions,
  jpe-ai-voice,
  # Which persona this bundle carries. The value is BOTH the catalog fragment
  # basename (auto-ai-agent/<agent>.md) and the derivation name prefix, so a
  # bundle can never be named for one agent and filled with another's persona.
  #
  # Bundles use the shared skill set by default. A bundle may exclude skills
  # that are outside its declared destinations.
  agent ? "hermes",
  excludeSkills ? [ ],
  limits ? { },
  # Specialist-bundle additions. Both default to no-ops, so every bundle that
  # passes neither evaluates to the same derivation it evaluated to before
  # they existed:
  #
  # - vendorSkillTrees: namespace -> input or local path holding a `skills/` tree.
  #   The tree is copied byte-for-byte to skills/<namespace>/, one upstream
  #   directory per skill with every file preserved; no upstream file is ever
  #   edited in transit. A namespace that would land on a skills/ path the
  #   bundle already fills fails the build, like a shared-skill collision.
  # - soulAddendum: a markdown file appended to the composed SOUL.md after the
  #   named persona, for this bundle only.
  # - extraProfiles: a source tree whose files are copied over the repo's
  #   default soul/profiles addenda, for this bundle only. The defaults stay;
  #   the extra files are layered on top of them.
  vendorSkillTrees ? { },
  soulAddendum ? null,
  extraProfiles ? null,
}:

let
  inherit (pkgs) lib;

  # The catalog writes headings in prose case ("## You are Hermes"), so the
  # guard below needs the capitalized form. Derived rather than passed as a
  # second argument: two independent strings could disagree, and the failure
  # would be a bundle whose guard silently matches nothing.
  agentName = lib.toUpper (lib.substring 0 1 agent) + lib.substring 1 (lib.stringLength agent) agent;

  # Resolves an allowlist entry's `input` name to its store path. A new source
  # input must be added here and to the function arguments, so an entry can
  # never name an input this derivation does not actually receive.
  sharedSkillInputs = {
    inherit browser-use claude-code-plugins jpe-ai-voice;
  };

  allowlist = lib.filter (entry: !(builtins.elem entry.target excludeSkills)) (
    import ../data/shared-skills-allowlist.nix
  );

  copyShared = lib.concatMapStrings (entry: ''
    if [ -e "$out/skills/${entry.target}" ]; then
      echo "shared skill '${entry.target}' collides with a local data/skills copy;" >&2
      echo "delete the local copy in the same change — ending the duplication is the point" >&2
      exit 1
    fi
    mkdir -p "$out/skills/${entry.target}"
    cp -R ${sharedSkillInputs.${entry.input}}/${entry.skill}/. "$out/skills/${entry.target}/"
  '') allowlist;

  # Vendored skill trees, the SOUL addendum, and extra profile files, appended
  # to the builder script below. The default (empty) case contributes no bytes
  # at all, so bundles that use none of the additions keep a byte-identical
  # builder script — and therefore a byte-identical store path. The base script
  # already ends with a blank line, so the leading newline each piece carries
  # is trimmed.
  specialistSteps =
    let
      vendor = lib.concatStrings (
        lib.attrValues (
          lib.mapAttrs (namespace: input: ''
            if [ -e "$out/skills/${namespace}" ]; then
              echo "vendored skill tree '${namespace}' collides with an existing skills/ path;" >&2
              exit 1
            fi
            mkdir -p "$out/skills/${namespace}"
            cp -R ${input}/skills/. "$out/skills/${namespace}/"
          '') vendorSkillTrees
        )
      );
      addendum = lib.optionalString (soulAddendum != null) ''
        cat ${soulAddendum} >> $out/SOUL.md
      '';
      # Store copies arrive read-only, so the default profile tree is made
      # writable before the extra files are layered over it. Runs after the
      # base script's profile copy, which is what makes it an overlay.
      extraProfilesStep = lib.optionalString (extraProfiles != null) ''
        chmod -R u+w $out/soul/profiles
        cp -R ${extraProfiles}/. $out/soul/profiles/
      '';
    in
    lib.removePrefix "\n" (vendor + addendum + extraProfilesStep);
in

pkgs.runCommand "${agent}-bundle" { } (
  ''
    mkdir -p "$out"
    printf '%s\n' ${lib.escapeShellArg (builtins.toJSON (lib.recursiveUpdate (lib.importJSON ../data/context-limits.json) limits))} > "$out/limits.json"

    mkdir -p $out/skills
    cp -R ${../data/skills}/. $out/skills/
    mkdir -p $out/plugins
    cp -R ${../plugins}/. $out/plugins/
    # Copies from the store arrive read-only, which would block writing shared
    # skills into the same tree.
    chmod -R u+w $out/skills

    ${copyShared}

    # Local skills are copied as a tree; remove only the targets excluded by
    # this bundle after the shared skills have been copied.
    ${lib.concatMapStrings (target: ''
      rm -rf "$out/skills/${target}"
    '') excludeSkills}

    # SOUL.md = provenance comment + the two catalog bodies. Each OKF document
    # begins with YAML frontmatter bounded by `---`; sed removes only that first
    # block and passes the model-directed body byte-for-byte thereafter.
    {
      printf '<!-- managed by nix-hermes (lib/bundle.nix); sources: %s -->\n' \
        "ai-llm-prompts auto-ai-agent/autonomous-base.md + auto-ai-agent/${agent}.md"
      sed '1,/^---$/d' \
        ${ai-llm-prompts}/auto-ai-agent/autonomous-base.md
      printf '\n'
      sed '1,/^---$/d' \
        ${ai-llm-prompts}/auto-ai-agent/${agent}.md
      printf '\n'
    } > $out/SOUL.md

    # Rules stay outside the always-on persona and are read by path.
    mkdir -p $out/rules/always-on $out/rules/on-demand
    cp ${ai-assistant-instructions}/AGENTS.md $out/rules/always-on/AGENTS.md
    for rule in soul operating-core public-disclosure; do
      cp ${ai-assistant-instructions}/agentsmd/rules/$rule.md $out/rules/always-on/$rule.md
    done
    cp -R ${ai-assistant-instructions}/agentsmd/rules/on-demand/. $out/rules/on-demand/

    mkdir -p $out/soul/profiles
    cp -R ${../data/soul/profiles}/. $out/soul/profiles/

    # The base block must have been extracted (guards an upstream fence rename).
    grep -q 'autonomous engineering agent' $out/SOUL.md
    grep -q '^## You are ${agentName}' $out/SOUL.md
    ! grep -q '^type: LLM Prompt' $out/SOUL.md

  ''
  + specialistSteps
)
