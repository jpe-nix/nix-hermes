{
  description = "Shared content bundle (skills, plugins, and SOUL persona) for the Hermes autonomous agent";

  inputs = {
    pins.url = "github:jpe-nix/jpe-nix-inputs-pins?ref=v0";

    # The pins flake owns the unstable channel branch. Renovate's Nix lock-file
    # maintenance refreshes the locked revision.
    nixpkgs.follows = "pins/nixpkgs-unstable";

    flake-parts = {
      url = "github:hercules-ci/flake-parts";
      inputs.nixpkgs-lib.follows = "nixpkgs";
    };

    dryvist-github = {
      url = "github:JacobPEvans/.github?ref=v1";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # Immutable source of truth for the shared autonomous base and Hermes
    # surface prompts. Repo-local skills stay owned by this repository.
    #
    # Tracks the default branch. checks/validate-skills.nix asserts the SOUL
    # content this input must carry (shared base, Hermes surface, delegation
    # doctrine), so a relock to a revision that drops any of it fails the
    # build rather than shipping quietly.
    #
    # Compare CONTENT, not the store path. These derivations are
    # input-addressed, so a relock moves hermes-bundle's path even when every
    # shipped byte is the same — a path change proves nothing on its own.
    ai-llm-prompts = {
      url = "git+https://github.com/jpe-ai-agents/ai-llm-prompts?ref=v1&rev=bcb7010a3a94b42462307463cbb888394b37d1c6&shallow=1";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # Owner of cross-harness skills — the ones whose behavior must be identical
    # here and on the workstation CLIs. This is the plugin marketplace, and it
    # owns every skill in the estate that is not authored in data/skills here.
    # Consumed only through data/shared-skills-allowlist.nix, never wholesale.
    # Not a flake.
    #
    # The marketplace layout is Claude Code's, but each allowlisted skill is
    # reviewed for cross-harness use and copied unchanged into this bundle.
    #
    # Tracks the default branch. checks/validate-skills.nix asserts that every
    # skill in data/shared-skills-allowlist.nix arrives with the frontmatter
    # the loader needs (`version` included), so a relock to a revision that
    # lacks it fails the build rather than shipping quietly.
    claude-code-plugins = {
      url = "github:JacobPEvans-ai/claude-code-plugins?ref=v6";
      flake = false;
    };

    # Official Browser Use skill source. The bundle takes only its reviewed
    # CLI skill, byte-for-byte, through data/shared-skills-allowlist.nix.
    browser-use = {
      url = "github:browser-use/browser-use";
      flake = false;
    };

    # Public engineering skills (MIT). The bundle takes only the reviewed
    # to-tickets skill, byte-for-byte, through data/shared-skills-allowlist.nix.
    mattpocock-skills = {
      url = "github:mattpocock/skills?ref=v1.3.2";
      flake = false;
    };

    # Public skills for the areas of the coding loop. The bundle takes only the
    # reviewed ones, byte-for-byte, through data/shared-skills-allowlist.nix.
    awesome-copilot = {
      url = "github:github/awesome-copilot";
      flake = false;
    };
    grafana-skills = {
      url = "github:grafana/skills";
      flake = false;
    };
    hashicorp-agent-skills = {
      url = "github:hashicorp/agent-skills";
      flake = false;
    };
    olafkfreund-nix-skills = {
      url = "github:olafkfreund/nix-skills";
      flake = false;
    };

    # Voice-learning skill source. The bundle takes only the voice-learn skill
    # through data/shared-skills-allowlist.nix.
    jpe-ai-voice = {
      url = "github:JacobPEvans/jpe-ai-voice?ref=v1";
      flake = false;
    };

    # Official Splunk agent skills. Consumed only by the Splunk specialist
    # bundle: lib/bundle.nix copies the whole upstream skills/ tree
    # byte-for-byte under skills/splunk/, one directory per skill, and never
    # edits an upstream file in transit. Not a flake.
    #
    # The repository publishes no release tags, so the lock pins the newest
    # commit of the default branch.
    splunk-agent-skills = {
      url = "github:splunk/splunk-agent-skills";
      flake = false;
    };
  };

  outputs =
    inputs@{ flake-parts, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];

      imports = [
        inputs.dryvist-github.flakeModules.dev-hygiene
      ];

      perSystem =
        { pkgs, ... }:
        let
          # One derivation per agent, differing in catalog surface and any
          # scope-specific skill exclusions. A specialist bundle may pass a
          # third argument with further lib/bundle.nix additions (vendored
          # skill trees, a SOUL addendum); the plain bundles pass { }.
          mkBundle =
            agent: excludeSkills: extra:
            import ./lib/bundle.nix (
              {
                inherit pkgs agent excludeSkills;
                inherit (inputs)
                  ai-llm-prompts
                  awesome-copilot
                  browser-use
                  claude-code-plugins
                  grafana-skills
                  hashicorp-agent-skills
                  jpe-ai-voice
                  mattpocock-skills
                  olafkfreund-nix-skills
                  splunk-agent-skills
                  ;
              }
              // extra
            );

          # Still named `bundle` because the skills check below consumes it, and
          # what that check validates — skill frontmatter and the Hermes SOUL
          # sentinels — is either identical across bundles or Hermes-specific.
          bundle = mkBundle "hermes" [ ] { };

          # Bound rather than written inline under `packages` because it has to
          # appear in BOTH packages and checks. The checks entry is the
          # load-bearing one; see there for why.
          donnaBundle = mkBundle "donna" [ ] { };
          # Pepper omits five tracker, monitoring, docs, incident, and voice skills Hermes and Donna retain.
          pepperExcludedSkills = [
            "dryvist/github-issues"
            "dryvist/splunk-monitor"
            "dryvist/docs-pr"
            "dryvist/zammad-incidents"
            "dryvist/voice-learn"
          ];
          pepperBundle = mkBundle "pepper" pepperExcludedSkills { };

          # Splunk specialist: the Hermes bundle plus the official Splunk agent
          # skills vendored under skills/splunk/ and a specialty addendum
          # appended to its SOUL.md. The persona stays Hermes' — the addendum
          # is this output's only SOUL difference.
          splunkSpecialistBundle = mkBundle "hermes" [ "splunk/field-extraction-and-cim-mapping" ] {
            vendorSkillTrees = {
              splunk = inputs.splunk-agent-skills;
            };
            soulAddendum = pkgs.concatText "splunk-soul-addendum.md" [
              ./data/soul/splunk-specialist.md
              ./data/soul/insiders-splunk-secrets.md
            ];
            # Room for the Splunk secrets list; the role deploys the same character limit.
            limits = {
              soul_base_max_tokens = 3400;
              soul_max_tokens = 4000;
              context_file_max_chars = 24000;
            };
          };

          # Jarvis runs the smart home. His own skills are not part of this bundle.
          jarvisBundle = mkBundle "jarvis" [ ] { };

          # Exercises the extraProfiles addition: the repo's default profile
          # addenda plus one extra file layered on top of them.
          extraProfilesBundle = mkBundle "hermes" [ ] {
            extraProfiles = ./tests/fixtures/extra-profiles;
          };

          contextBudgetChecks = import ./checks/context-budget.nix {
            inherit pkgs;
            hermesBundle = bundle;
            inherit donnaBundle jarvisBundle;
            splunkBundle = splunkSpecialistBundle;
          };
        in
        {
          # data/ is verbatim agent content (skills + SOUL variant) consumed
          # byte-for-byte by the hermes_agent Ansible role — formatters and
          # markdown lint must never rewrite it (prompt fragments legitimately
          # violate MD041 etc.).
          treefmt.settings.global.excludes = [ "data/**" ];
          pre-commit.settings.hooks.markdownlint-cli2.excludes = [ "^data/" ];

          # The bundle builder, exported for other flakes: mkBundle lets a
          # consumer build a bundle with this repository's builder against its
          # own SOUL addendum and extra profile files instead of copying the
          # builder. flake-parts surfaces this per system, as in
          # <flake>.legacyPackages.${system}.mkBundle.
          legacyPackages = {
            inherit mkBundle;
          };

          packages = {
            hermes-bundle = bundle;
            donna-bundle = donnaBundle;
            pepper-bundle = pepperBundle;
            jarvis-bundle = jarvisBundle;
            splunk-specialist-bundle = splunkSpecialistBundle;
            default = bundle;
          };

          checks = {
            inherit (contextBudgetChecks)
              context-budget
              context-budget-fixture
              ;

            validate-skills = import ./checks/validate-skills.nix {
              inherit
                pkgs
                bundle
                donnaBundle
                pepperBundle
                pepperExcludedSkills
                ;
              splunkBundle = splunkSpecialistBundle;
            };

            validate-new-skills = import ./checks/validate-new-skills.nix {
              inherit pkgs bundle;
            };

            inherit (import ./checks/unit-tests.nix { inherit pkgs; }) plugin-tests skill-tests;

            # Listed as a CHECK, not merely a package, because `nix flake
            # check` EVALUATES packages without building them — it prints
            # "build skipped" and passes. Confirmed against a probe flake whose
            # package builder was `exit 1`: flake check reported it green.
            #
            # That distinction is the whole point here. Everything proving this
            # bundle is correct — the shared base block arrived, the Donna
            # surface arrived, no OKF frontmatter leaked — is asserted inside
            # the derivation's builder (lib/bundle.nix), so a package that is
            # never built asserts nothing while still showing a green check.
            # A stale or renamed ai-llm-prompts fragment would ship silently,
            # which is the exact failure mode validate-skills prevents for
            # Hermes.
            #
            # hermes-bundle needs no equivalent line only because
            # validate-skills takes it as an input, and that dependency is what
            # forces its build. Delete that check and Hermes loses this
            # protection too — the coverage is a side effect, not a decision.
            donna-bundle = donnaBundle;
            pepper-bundle = pepperBundle;
            jarvis-bundle = jarvisBundle;
            # Nothing else consumes it, so this entry is what makes `nix flake
            # check` actually build it and run the builder's assertions — the
            # same reasoning as the two above.
            splunk-specialist-bundle = splunkSpecialistBundle;

            # The extraProfiles addition asserts nothing inside the builder,
            # so this check builds the bundle and asserts both halves of the
            # contract: the extra file arrived, and a default profile is still
            # there beside it — the addition overlays the defaults, it does
            # not replace them.
            extra-profiles-bundle = pkgs.runCommand "extra-profiles-bundle" { } ''
              test -f ${extraProfilesBundle}/soul/profiles/fixture-extra.md
              test -f ${extraProfilesBundle}/soul/profiles/splunk-admin.md
              touch $out
            '';
          };
        };
    };
}
