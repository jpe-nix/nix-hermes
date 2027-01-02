# Changelog

## [0.47.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.47.0...nix-hermes-v0.47.1) (2027-01-02)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 171fd8f ([#404](https://github.com/jpe-nix/nix-hermes/issues/404)) ([fac3186](https://github.com/jpe-nix/nix-hermes/commit/fac318660126e1b58c844c029c3117018c2d1039))

## [0.47.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.46.1...nix-hermes-v0.47.0) (2027-01-02)


### Features

* add a Splunk specialist bundle output ([#282](https://github.com/jpe-nix/nix-hermes/issues/282)) ([038248a](https://github.com/jpe-nix/nix-hermes/commit/038248afe68b4146bdf33e0e9276d131c424fc30))
* **agent:** autonomous zcode run j-3db3b8c3c27b03d0 ([#231](https://github.com/jpe-nix/nix-hermes/issues/231)) ([af91e6e](https://github.com/jpe-nix/nix-hermes/commit/af91e6e819aa884682b8ae36a3284d3d9d73fefa))
* **agent:** opencode-qwen run j-33b426e2fea794f9 ([398f465](https://github.com/jpe-nix/nix-hermes/commit/398f465123f13e232ef6bd878b273e30a97d9e7b))
* **agent:** qwen-code run j-129c6f3b4957b91b ([038248a](https://github.com/jpe-nix/nix-hermes/commit/038248afe68b4146bdf33e0e9276d131c424fc30))
* **agent:** zcode run j-3db3b8c3c27b03d0 ([af91e6e](https://github.com/jpe-nix/nix-hermes/commit/af91e6e819aa884682b8ae36a3284d3d9d73fefa))
* build a bundle for Jarvis with the smart-home skills ([#326](https://github.com/jpe-nix/nix-hermes/issues/326)) ([e0e6cc4](https://github.com/jpe-nix/nix-hermes/commit/e0e6cc4671dfb869f6ae8637627b14d23818d96e))
* bundle Browser Use skill for Hermes ([#63](https://github.com/jpe-nix/nix-hermes/issues/63)) ([8fab163](https://github.com/jpe-nix/nix-hermes/commit/8fab163625cc12ec1787bdfda17230fbe018ab95))
* bundle the voice-learn skill ([#219](https://github.com/jpe-nix/nix-hermes/issues/219)) ([c2fa366](https://github.com/jpe-nix/nix-hermes/commit/c2fa366040c0b172b7f51d533b850d46982503d5))
* **bundle:** add pepper-bundle ([#238](https://github.com/jpe-nix/nix-hermes/issues/238)) ([ddb38be](https://github.com/jpe-nix/nix-hermes/commit/ddb38be5dd4ced10a3abcfd47c58b0abce9a2297))
* **bundle:** build a bundle per agent, and add donna-bundle ([#54](https://github.com/jpe-nix/nix-hermes/issues/54)) ([0f64c92](https://github.com/jpe-nix/nix-hermes/commit/0f64c92d29becb65328091f315c2bdaccd3ffa26))
* **bundle:** export mkBundle and accept extra profile files ([#296](https://github.com/jpe-nix/nix-hermes/issues/296)) ([66e07ca](https://github.com/jpe-nix/nix-hermes/commit/66e07ca8b85a1ceea7d06926dacaedd2becf05c2))
* **bundle:** lean SOUL, context limits data file, and real-tokenizer budget check ([#195](https://github.com/jpe-nix/nix-hermes/issues/195)) ([466661c](https://github.com/jpe-nix/nix-hermes/commit/466661c57d194bd3cad440d62c6ebb563ab45b37))
* **bundle:** ship the agentsmd always-on rules into SOUL.md ([#92](https://github.com/jpe-nix/nix-hermes/issues/92)) ([78f7cf0](https://github.com/jpe-nix/nix-hermes/commit/78f7cf08445a803da21e8e63fe5f205e0bc0992d))
* **ci:** refresh nixpkgs channel pin on a schedule ([#33](https://github.com/jpe-nix/nix-hermes/issues/33)) ([bee0ced](https://github.com/jpe-nix/nix-hermes/commit/bee0cedfcb35aa0c14a82964c64ee034a5aa664d))
* **ci:** relock the whole flake into a single pull request ([#50](https://github.com/jpe-nix/nix-hermes/issues/50)) ([255bc19](https://github.com/jpe-nix/nix-hermes/commit/255bc19a535196c0d81e585b07c0e6934e1e12a1))
* **clerk-envelope-guard:** back every ok reply with tool results of the same turn ([#320](https://github.com/jpe-nix/nix-hermes/issues/320)) ([cd93a63](https://github.com/jpe-nix/nix-hermes/commit/cd93a63281cba5376c2bd3df0c7a70f303909ab2))
* **clerk-envelope-guard:** enforce clerk JSON envelope ([#299](https://github.com/jpe-nix/nix-hermes/issues/299)) ([b430e8c](https://github.com/jpe-nix/nix-hermes/commit/b430e8cc903ef1dde0b3e0907c70bcd1f8696b83))
* consume central Hermes prompts ([#18](https://github.com/jpe-nix/nix-hermes/issues/18)) ([780e8d8](https://github.com/jpe-nix/nix-hermes/commit/780e8d837302a91bbe8b430f98978c5bd9eab1d0))
* consume central Hermes prompts (commit-pinned ai-llm-prompts input) ([#25](https://github.com/jpe-nix/nix-hermes/issues/25)) ([c9f9a67](https://github.com/jpe-nix/nix-hermes/commit/c9f9a679fb897e872efdc338b90f132618dcc401))
* **curtain-tools:** render a text drawing into curtain GIFs ([#346](https://github.com/jpe-nix/nix-hermes/issues/346)) ([c36bbb4](https://github.com/jpe-nix/nix-hermes/commit/c36bbb4bf1d07874cb74093f06f94758c7f5fb7a))
* deliver the public to-tickets skill in the Hermes bundles ([#384](https://github.com/jpe-nix/nix-hermes/issues/384)) ([1ec00a9](https://github.com/jpe-nix/nix-hermes/commit/1ec00a9d10d2d76b30f7d5750159c9cf3c1f07e0))
* **dryvist-guardrails:** limit listed jobs to the Inbox clerk ([#352](https://github.com/jpe-nix/nix-hermes/issues/352)) ([2479f7b](https://github.com/jpe-nix/nix-hermes/commit/2479f7ba8faa33881b0f28bfc9d985f9fc92e5ef))
* **dryvist-guardrails:** trim text before a clerk's JSON reply ([#263](https://github.com/jpe-nix/nix-hermes/issues/263)) ([1da3a24](https://github.com/jpe-nix/nix-hermes/commit/1da3a24a00b8dd6ad69be9194cc9c29249f500ff))
* **guardrails:** keep scheduled jobs from a chat to prompt, schedule and page ([#338](https://github.com/jpe-nix/nix-hermes/issues/338)) ([a07640a](https://github.com/jpe-nix/nix-hermes/commit/a07640a5858787e5a9efd3938e354dd09c8b8721))
* hermes-bundle flake — skills + composed SOUL persona ([f381837](https://github.com/jpe-nix/nix-hermes/commit/f3818375c385095fb8cca21e47bbd99b2bfeba41))
* **hermes:** bundle monitoring-first skill ([#135](https://github.com/jpe-nix/nix-hermes/issues/135)) ([b13c5ba](https://github.com/jpe-nix/nix-hermes/commit/b13c5ba9e651c2d1bd9bbfad33fb629604d66b34))
* **plugins:** add dryvist-guardrails pre-tool-call plugin ([#225](https://github.com/jpe-nix/nix-hermes/issues/225)) ([ee14aaa](https://github.com/jpe-nix/nix-hermes/commit/ee14aaae314aae32e9a47e0108e754499986b71b))
* repin ai-llm-prompts to pick up the Hermes output contract ([#46](https://github.com/jpe-nix/nix-hermes/issues/46)) ([c01d118](https://github.com/jpe-nix/nix-hermes/commit/c01d118507d8da71fcf065cb03e27079839ad4ec))
* **skills:** add docs-starlight-authoring skill ([#38](https://github.com/jpe-nix/nix-hermes/issues/38)) ([e5e6ccc](https://github.com/jpe-nix/nix-hermes/commit/e5e6cccde156acc69777b531556b772f997e5ef9))
* **skills:** add dryvist/self-audit self-correction loop skill ([#73](https://github.com/jpe-nix/nix-hermes/issues/73)) ([9837051](https://github.com/jpe-nix/nix-hermes/commit/9837051082994f0a0745fcd170111731ca972f06))
* **skills:** add hardware/disk-failure lens to splunk-monitor ([#29](https://github.com/jpe-nix/nix-hermes/issues/29)) ([f0bfb44](https://github.com/jpe-nix/nix-hermes/commit/f0bfb44fc09ae848441aade064eee4a4ef923c1e))
* **skills:** adopt github-code-search into the Hermes bundle ([#68](https://github.com/jpe-nix/nix-hermes/issues/68)) ([f1bb65d](https://github.com/jpe-nix/nix-hermes/commit/f1bb65d23a9d97398293d2ccea18ef5514f31afc))
* **skills:** allowlist openbao-secrets, drop dead delegate-to-router ([#93](https://github.com/jpe-nix/nix-hermes/issues/93)) ([495d78b](https://github.com/jpe-nix/nix-hermes/commit/495d78b0f925b1e641b350ade1d807c88dd75b4e))
* **skills:** cover all show lights and leave the plate check to a person ([#332](https://github.com/jpe-nix/nix-hermes/issues/332)) ([428cf58](https://github.com/jpe-nix/nix-hermes/commit/428cf58948a004c1220d7cc3665b1b44516f5993))
* **skills:** deliver the reviewed public skills of five areas ([#392](https://github.com/jpe-nix/nix-hermes/issues/392)) ([9f04ee0](https://github.com/jpe-nix/nix-hermes/commit/9f04ee0da41f01c6f7a683c7b3f0d05c6f3f3ebb))
* **skills:** harden zammad-incidents dedup, severity map, auto-close ([#6](https://github.com/jpe-nix/nix-hermes/issues/6)) ([be90c11](https://github.com/jpe-nix/nix-hermes/commit/be90c111f6135586ef2f5c5dae7f2094fdfeb6b7))
* **skills:** open Hermes doc PRs ready with human:review instead of as drafts ([#203](https://github.com/jpe-nix/nix-hermes/issues/203)) ([406d9c5](https://github.com/jpe-nix/nix-hermes/commit/406d9c5c3b13e0bc0e785b9e2b1e68a91ced003d))
* **skills:** openrouter-models — discovery, budgeted escalation, request lane ([#19](https://github.com/jpe-nix/nix-hermes/issues/19)) ([8de5c7f](https://github.com/jpe-nix/nix-hermes/commit/8de5c7f1c6feebf300722fe5ea70b26a9b4c87bb))
* **skills:** PR-review and repo-crawl skills for the Hermes PR agent ([#120](https://github.com/jpe-nix/nix-hermes/issues/120)) ([ebe25a2](https://github.com/jpe-nix/nix-hermes/commit/ebe25a2e7e9a7adf530adc0a42ffece04e057869))
* **skills:** zammad-incidents files tickets as its own token identity ([#17](https://github.com/jpe-nix/nix-hermes/issues/17)) ([bf927e9](https://github.com/jpe-nix/nix-hermes/commit/bf927e91710955f3615500654cbb2b20014f0ca0))
* **soul:** declare router model-fabric access incl. OpenRouter aliases ([#13](https://github.com/jpe-nix/nix-hermes/issues/13)) ([1dbcc57](https://github.com/jpe-nix/nix-hermes/commit/1dbcc57785eeb823fcf44635404426291a1cc05c))
* **splunk-monitor:** add UniFi gateway log guidance ([#216](https://github.com/jpe-nix/nix-hermes/issues/216)) ([8ec3d7f](https://github.com/jpe-nix/nix-hermes/commit/8ec3d7fad71431e3f939bd68e94da0c25b25497f))
* **splunk-monitor:** platform semantics reference for tstats and rest queries ([#256](https://github.com/jpe-nix/nix-hermes/issues/256)) ([8acdfea](https://github.com/jpe-nix/nix-hermes/commit/8acdfeaecad233f3c4628b8f863fc6a44c5c9574))
* **splunk:** add Insider's Splunk Secrets to the specialist prompt ([#349](https://github.com/jpe-nix/nix-hermes/issues/349)) ([634025c](https://github.com/jpe-nix/nix-hermes/commit/634025cbd6f582b4e6c45a5ff0c49b08a57f535e))
* **youtrack-bulk:** post approval cards in the shared card format ([#314](https://github.com/jpe-nix/nix-hermes/issues/314)) ([600c46f](https://github.com/jpe-nix/nix-hermes/commit/600c46f7cbe730e2e5b9cd8ee0f9f6176a178719))
* **youtrack-bulk:** Slack-approved bulk preview and apply ([#286](https://github.com/jpe-nix/nix-hermes/issues/286)) ([98991b7](https://github.com/jpe-nix/nix-hermes/commit/98991b752bee7cb32d020d912f6ab7ef9d781ad3))
* **youtrack-tools:** add deterministic YouTrack tools ([#287](https://github.com/jpe-nix/nix-hermes/issues/287)) ([41731ed](https://github.com/jpe-nix/nix-hermes/commit/41731ed50e98cdf9a12f7c46d2889b349dfe8f82))
* **youtrack-tools:** create verified issue batches ([#290](https://github.com/jpe-nix/nix-hermes/issues/290)) ([1df7f12](https://github.com/jpe-nix/nix-hermes/commit/1df7f12af5a44016924f74f36df8d9e9498cfcf5))
* **youtrack-tools:** deterministic paging, set-parent and remove-link tools ([41731ed](https://github.com/jpe-nix/nix-hermes/commit/41731ed50e98cdf9a12f7c46d2889b349dfe8f82))
* **zammad-incidents:** file incidents through a search-then-append-or-create helper ([b64c8cb](https://github.com/jpe-nix/nix-hermes/commit/b64c8cbd8a0da1f8e1c47e9bd18bd10e74981e5c))
* **zammad-incidents:** file incidents through a search-then-append-or-create helper ([fcfadb7](https://github.com/jpe-nix/nix-hermes/commit/fcfadb74c9b974d5a409adadfbe7c0fe3872b18e))
* **zammad-incidents:** typed tickets with per-type closure rules ([#86](https://github.com/jpe-nix/nix-hermes/issues/86)) ([5b8434a](https://github.com/jpe-nix/nix-hermes/commit/5b8434a109547ad4136414282f18dbeea9a21140))


### Bug Fixes

* **agents:** restore the trailing newline on AGENTS.md ([#80](https://github.com/jpe-nix/nix-hermes/issues/80)) ([3e03350](https://github.com/jpe-nix/nix-hermes/commit/3e03350a05c2dc699bca84fd3d9b225b271170a8))
* **checks:** count context budgets with the Qwen4 tokenizer ([#269](https://github.com/jpe-nix/nix-hermes/issues/269)) ([015fd58](https://github.com/jpe-nix/nix-hermes/commit/015fd5853eb0f0c11461c29cf26ff032b484adb2))
* **ci:** pass the org release App key to the reusable release-please workflow ([945fa1e](https://github.com/jpe-nix/nix-hermes/commit/945fa1e194a976f7df16bd004ddd56d558d86bb6))
* **clerk-envelope-guard:** say where a broken JSON reply breaks ([#387](https://github.com/jpe-nix/nix-hermes/issues/387)) ([9b406ec](https://github.com/jpe-nix/nix-hermes/commit/9b406ecad8d2799cbc4596e29ccc0225dd0f4154))
* **clerk-envelope-guard:** treat text copied from a tool result as the record's words ([#329](https://github.com/jpe-nix/nix-hermes/issues/329)) ([a73b46c](https://github.com/jpe-nix/nix-hermes/commit/a73b46c6de70762f9ce15fc17032e2536977d7d0))
* **clerk-envelope-guard:** withhold a finished write claim that no tool call backs ([#323](https://github.com/jpe-nix/nix-hermes/issues/323)) ([6f8a0a4](https://github.com/jpe-nix/nix-hermes/commit/6f8a0a4e1401217993d16fe7885a34fad1f34a1e))
* **deps:** bump the ai-llm-prompts input to v1.193.0 ([#302](https://github.com/jpe-nix/nix-hermes/issues/302)) ([905a122](https://github.com/jpe-nix/nix-hermes/commit/905a1228770e40861f11e228b89fd5bb3a1089ca))
* **deps:** update ai-llm-prompts digest to 1a2fd34 ([#366](https://github.com/jpe-nix/nix-hermes/issues/366)) ([8872986](https://github.com/jpe-nix/nix-hermes/commit/88729865ae7a3195b71d132dec89d26372b1622c))
* **deps:** update ai-llm-prompts digest to 273948f ([#379](https://github.com/jpe-nix/nix-hermes/issues/379)) ([a4baecd](https://github.com/jpe-nix/nix-hermes/commit/a4baecd52e94e1b69eb4aca6afd6a24df14df570))
* **deps:** update ai-llm-prompts digest to 37fc3ce ([#394](https://github.com/jpe-nix/nix-hermes/issues/394)) ([8c07526](https://github.com/jpe-nix/nix-hermes/commit/8c07526edbba0e433c9877cf7c9ed77fa64a6ebf))
* **deps:** update ai-llm-prompts digest to 68995e3 ([#363](https://github.com/jpe-nix/nix-hermes/issues/363)) ([44cee54](https://github.com/jpe-nix/nix-hermes/commit/44cee5464e4b515ebbc0669708994256ae3d6724))
* **deps:** update ai-llm-prompts digest to 6e94c29 ([#398](https://github.com/jpe-nix/nix-hermes/issues/398)) ([d20f8d1](https://github.com/jpe-nix/nix-hermes/commit/d20f8d13640ec179e068ffe3427e8fe1d156e7d5))
* **deps:** update ai-llm-prompts digest to 7e3d25d ([#393](https://github.com/jpe-nix/nix-hermes/issues/393)) ([b7a9baa](https://github.com/jpe-nix/nix-hermes/commit/b7a9baa82ac03101e6cdf709a99d965fadea968f))
* **deps:** update ai-llm-prompts digest to 9c4cdd2 ([#369](https://github.com/jpe-nix/nix-hermes/issues/369)) ([55d3436](https://github.com/jpe-nix/nix-hermes/commit/55d3436982b256046ea9918c7d69bbdea7c67012))
* **deps:** update ai-llm-prompts digest to b3abfbc ([#357](https://github.com/jpe-nix/nix-hermes/issues/357)) ([d8c728f](https://github.com/jpe-nix/nix-hermes/commit/d8c728f540a153b0e0e2f800ea623c82e5555d3b))
* **deps:** update ai-llm-prompts digest to bcb7010 ([#400](https://github.com/jpe-nix/nix-hermes/issues/400)) ([b30fbac](https://github.com/jpe-nix/nix-hermes/commit/b30fbac86fc45f51565f1d081a88713b535aebc2))
* **deps:** update ai-llm-prompts digest to d086ecf ([#372](https://github.com/jpe-nix/nix-hermes/issues/372)) ([4110256](https://github.com/jpe-nix/nix-hermes/commit/4110256edb91a966132f12d8f6a8b2c8c89b7eaa))
* **deps:** update ai-llm-prompts digest to f4d0416 ([#382](https://github.com/jpe-nix/nix-hermes/issues/382)) ([4f95890](https://github.com/jpe-nix/nix-hermes/commit/4f95890a4d4013ebe27cf18ba0b9daa95963f282))
* **deps:** update ai-llm-prompts digest to f7f1790 ([#361](https://github.com/jpe-nix/nix-hermes/issues/361)) ([297d951](https://github.com/jpe-nix/nix-hermes/commit/297d951abcd7991b01a6a5efd0fa0ce39fd2b618))
* **deps:** update the ai-llm-prompts input to v1.247.0 ([#353](https://github.com/jpe-nix/nix-hermes/issues/353)) ([ced28a1](https://github.com/jpe-nix/nix-hermes/commit/ced28a1add87fabb787988947f1902c67fd79f1c))
* **flake:** name the current owner for moved inputs ([#272](https://github.com/jpe-nix/nix-hermes/issues/272)) ([9f755e9](https://github.com/jpe-nix/nix-hermes/commit/9f755e9e89c245daa94d1f6df23cac7279c15500))
* **flake:** name the current owner for moved inputs ([#273](https://github.com/jpe-nix/nix-hermes/issues/273)) ([398f465](https://github.com/jpe-nix/nix-hermes/commit/398f465123f13e232ef6bd878b273e30a97d9e7b))
* **flake:** track branches for owned inputs ([#113](https://github.com/jpe-nix/nix-hermes/issues/113)) ([2f453d1](https://github.com/jpe-nix/nix-hermes/commit/2f453d161bf10374ebd25c869e75d18e15cea31e))
* **github-issues:** read GitHub through the gh wrapper and make the skill read-only ([#278](https://github.com/jpe-nix/nix-hermes/issues/278)) ([c7c939d](https://github.com/jpe-nix/nix-hermes/commit/c7c939d856d84ff2f0b68a81ae005742ffb9b092))
* **pepper:** ship only Pepper skills in the Pepper bundle ([#248](https://github.com/jpe-nix/nix-hermes/issues/248)) ([b62212e](https://github.com/jpe-nix/nix-hermes/commit/b62212e9f5d6416d84df2eff0521e1a60f22abf6))
* **pepper:** ship only Pepper's own skills in the Pepper bundle ([b62212e](https://github.com/jpe-nix/nix-hermes/commit/b62212e9f5d6416d84df2eff0521e1a60f22abf6))
* **plugins:** read YouTrack settings through the Hermes secret scope ([#303](https://github.com/jpe-nix/nix-hermes/issues/303)) ([b8c74b9](https://github.com/jpe-nix/nix-hermes/commit/b8c74b93fcbafb104a9084d9585b928df64784d9))
* **renovate:** track flake inputs pinned to an explicit revision ([#61](https://github.com/jpe-nix/nix-hermes/issues/61)) ([f4c04b5](https://github.com/jpe-nix/nix-hermes/commit/f4c04b51b69213ee595bbff3c608e9425455ee47))
* **skills:** remove the smart-home skills from this repository ([#334](https://github.com/jpe-nix/nix-hermes/issues/334)) ([b52172b](https://github.com/jpe-nix/nix-hermes/commit/b52172bdaff112879fa2cf69425cbabe34d49d7a))
* **skills:** rename the docs authoring skill to docs-authoring ([dd0472d](https://github.com/jpe-nix/nix-hermes/commit/dd0472da344683c685dd9b29b10be942d86a2731))
* **skills:** require kept skills to be directories and list excluded categories ([#249](https://github.com/jpe-nix/nix-hermes/issues/249)) ([8ae0eb1](https://github.com/jpe-nix/nix-hermes/commit/8ae0eb1cc5fc90985b9c0b2074403e68f2462b8e))
* **skills:** send the Zammad token in a header form that stays readable ([#359](https://github.com/jpe-nix/nix-hermes/issues/359)) ([2585fdc](https://github.com/jpe-nix/nix-hermes/commit/2585fdc4376061f609fca33ed6af38b792380fe5))
* **skills:** splunk-monitor must never pass an app parameter ([#5](https://github.com/jpe-nix/nix-hermes/issues/5)) ([3e51f26](https://github.com/jpe-nix/nix-hermes/commit/3e51f2628d27826b387cec6bc936c798c1f0967e))
* **skills:** update the private docs repository name ([#183](https://github.com/jpe-nix/nix-hermes/issues/183)) ([15fe512](https://github.com/jpe-nix/nix-hermes/commit/15fe512eba783423ea5133a77a9d78656c7e0445))
* **soul:** make the Splunk specialist decline requests outside its scope ([#308](https://github.com/jpe-nix/nix-hermes/issues/308)) ([bd2ac2c](https://github.com/jpe-nix/nix-hermes/commit/bd2ac2cbe7d81f501684d58182630063627d5a5b))
* **soul:** offer Splunk or Cribl help when declining out-of-scope requests ([#311](https://github.com/jpe-nix/nix-hermes/issues/311)) ([8205cae](https://github.com/jpe-nix/nix-hermes/commit/8205cae104475f07308e41730bc6af47ebe2d33d))
* **soul:** shorten the homelab-admin persona ([#390](https://github.com/jpe-nix/nix-hermes/issues/390)) ([01430ac](https://github.com/jpe-nix/nix-hermes/commit/01430ac070152eb754b8f735680929620a3e7fc7))
* **soul:** sync hermes-variant with the canonical ai-llm-prompts surface ([#22](https://github.com/jpe-nix/nix-hermes/issues/22)) ([a0deff6](https://github.com/jpe-nix/nix-hermes/commit/a0deff6b672af16b5ea6f1daf08924a108544357))
* **youtrack-bulk:** accept string ids, log upstream failures, pair envelope status with error ([#317](https://github.com/jpe-nix/nix-hermes/issues/317)) ([4a1a7e6](https://github.com/jpe-nix/nix-hermes/commit/4a1a7e6a772cd416f748149ac32ba21d9c3a7a88))
* **youtrack-tools:** create issues with a summary and a description only ([#343](https://github.com/jpe-nix/nix-hermes/issues/343)) ([0d853ee](https://github.com/jpe-nix/nix-hermes/commit/0d853eef63916aff508c0a30bfc427352cc92ee4))
* **youtrack-tools:** name a refused search query ([#376](https://github.com/jpe-nix/nix-hermes/issues/376)) ([2505de3](https://github.com/jpe-nix/nix-hermes/commit/2505de384dafb1ece0a2da214d38efb36ba7662c))

## [0.46.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.46.0...nix-hermes-v0.46.1) (2027-01-02)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 6e94c29 ([#398](https://github.com/jpe-nix/nix-hermes/issues/398)) ([d20f8d1](https://github.com/jpe-nix/nix-hermes/commit/d20f8d13640ec179e068ffe3427e8fe1d156e7d5))

## [0.46.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.45.2...nix-hermes-v0.46.0) (2027-01-02)


### Features

* **skills:** deliver the reviewed public skills of five areas ([#392](https://github.com/jpe-nix/nix-hermes/issues/392)) ([9f04ee0](https://github.com/jpe-nix/nix-hermes/commit/9f04ee0da41f01c6f7a683c7b3f0d05c6f3f3ebb))


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 37fc3ce ([#394](https://github.com/jpe-nix/nix-hermes/issues/394)) ([8c07526](https://github.com/jpe-nix/nix-hermes/commit/8c07526edbba0e433c9877cf7c9ed77fa64a6ebf))
* **deps:** update ai-llm-prompts digest to 7e3d25d ([#393](https://github.com/jpe-nix/nix-hermes/issues/393)) ([b7a9baa](https://github.com/jpe-nix/nix-hermes/commit/b7a9baa82ac03101e6cdf709a99d965fadea968f))
* **deps:** update ai-llm-prompts digest to f4d0416 ([#382](https://github.com/jpe-nix/nix-hermes/issues/382)) ([4f95890](https://github.com/jpe-nix/nix-hermes/commit/4f95890a4d4013ebe27cf18ba0b9daa95963f282))

## [0.45.2](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.45.1...nix-hermes-v0.45.2) (2027-01-02)


### Bug Fixes

* **soul:** shorten the homelab-admin persona ([#390](https://github.com/jpe-nix/nix-hermes/issues/390)) ([01430ac](https://github.com/jpe-nix/nix-hermes/commit/01430ac070152eb754b8f735680929620a3e7fc7))

## [0.45.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.45.0...nix-hermes-v0.45.1) (2027-01-01)


### Bug Fixes

* **clerk-envelope-guard:** say where a broken JSON reply breaks ([#387](https://github.com/jpe-nix/nix-hermes/issues/387)) ([9b406ec](https://github.com/jpe-nix/nix-hermes/commit/9b406ecad8d2799cbc4596e29ccc0225dd0f4154))

## [0.45.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.7...nix-hermes-v0.45.0) (2027-01-01)


### Features

* deliver the public to-tickets skill in the Hermes bundles ([#384](https://github.com/jpe-nix/nix-hermes/issues/384)) ([1ec00a9](https://github.com/jpe-nix/nix-hermes/commit/1ec00a9d10d2d76b30f7d5750159c9cf3c1f07e0))

## [0.44.7](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.6...nix-hermes-v0.44.7) (2026-12-31)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 273948f ([#379](https://github.com/jpe-nix/nix-hermes/issues/379)) ([a4baecd](https://github.com/jpe-nix/nix-hermes/commit/a4baecd52e94e1b69eb4aca6afd6a24df14df570))

## [0.44.6](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.5...nix-hermes-v0.44.6) (2026-12-31)


### Bug Fixes

* **youtrack-tools:** name a refused search query ([#376](https://github.com/jpe-nix/nix-hermes/issues/376)) ([2505de3](https://github.com/jpe-nix/nix-hermes/commit/2505de384dafb1ece0a2da214d38efb36ba7662c))

## [0.44.5](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.4...nix-hermes-v0.44.5) (2026-12-31)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to d086ecf ([#372](https://github.com/jpe-nix/nix-hermes/issues/372)) ([4110256](https://github.com/jpe-nix/nix-hermes/commit/4110256edb91a966132f12d8f6a8b2c8c89b7eaa))

## [0.44.4](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.3...nix-hermes-v0.44.4) (2026-12-30)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 9c4cdd2 ([#369](https://github.com/jpe-nix/nix-hermes/issues/369)) ([55d3436](https://github.com/jpe-nix/nix-hermes/commit/55d3436982b256046ea9918c7d69bbdea7c67012))

## [0.44.3](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.2...nix-hermes-v0.44.3) (2026-12-30)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 1a2fd34 ([#366](https://github.com/jpe-nix/nix-hermes/issues/366)) ([8872986](https://github.com/jpe-nix/nix-hermes/commit/88729865ae7a3195b71d132dec89d26372b1622c))

## [0.44.2](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.1...nix-hermes-v0.44.2) (2026-12-30)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to 68995e3 ([#363](https://github.com/jpe-nix/nix-hermes/issues/363)) ([44cee54](https://github.com/jpe-nix/nix-hermes/commit/44cee5464e4b515ebbc0669708994256ae3d6724))

## [0.44.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.44.0...nix-hermes-v0.44.1) (2026-12-29)


### Bug Fixes

* **deps:** update ai-llm-prompts digest to b3abfbc ([#357](https://github.com/jpe-nix/nix-hermes/issues/357)) ([d8c728f](https://github.com/jpe-nix/nix-hermes/commit/d8c728f540a153b0e0e2f800ea623c82e5555d3b))
* **deps:** update ai-llm-prompts digest to f7f1790 ([#361](https://github.com/jpe-nix/nix-hermes/issues/361)) ([297d951](https://github.com/jpe-nix/nix-hermes/commit/297d951abcd7991b01a6a5efd0fa0ce39fd2b618))
* **skills:** send the Zammad token in a header form that stays readable ([#359](https://github.com/jpe-nix/nix-hermes/issues/359)) ([2585fdc](https://github.com/jpe-nix/nix-hermes/commit/2585fdc4376061f609fca33ed6af38b792380fe5))

## [0.44.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.43.1...nix-hermes-v0.44.0) (2026-12-29)


### Features

* **dryvist-guardrails:** limit listed jobs to the Inbox clerk ([#352](https://github.com/jpe-nix/nix-hermes/issues/352)) ([2479f7b](https://github.com/jpe-nix/nix-hermes/commit/2479f7ba8faa33881b0f28bfc9d985f9fc92e5ef))

## [0.43.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.43.0...nix-hermes-v0.43.1) (2026-12-29)


### Bug Fixes

* **deps:** update the ai-llm-prompts input to v1.247.0 ([#353](https://github.com/jpe-nix/nix-hermes/issues/353)) ([ced28a1](https://github.com/jpe-nix/nix-hermes/commit/ced28a1add87fabb787988947f1902c67fd79f1c))

## [0.43.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.42.0...nix-hermes-v0.43.0) (2026-12-28)


### Features

* **splunk:** add Insider's Splunk Secrets to the specialist prompt ([#349](https://github.com/jpe-nix/nix-hermes/issues/349)) ([634025c](https://github.com/jpe-nix/nix-hermes/commit/634025cbd6f582b4e6c45a5ff0c49b08a57f535e))

## [0.42.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.41.1...nix-hermes-v0.42.0) (2026-12-26)


### Features

* **curtain-tools:** render a text drawing into curtain GIFs ([#346](https://github.com/jpe-nix/nix-hermes/issues/346)) ([c36bbb4](https://github.com/jpe-nix/nix-hermes/commit/c36bbb4bf1d07874cb74093f06f94758c7f5fb7a))

## [0.41.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.41.0...nix-hermes-v0.41.1) (2026-12-25)


### Bug Fixes

* **youtrack-tools:** create issues with a summary and a description only ([#343](https://github.com/jpe-nix/nix-hermes/issues/343)) ([0d853ee](https://github.com/jpe-nix/nix-hermes/commit/0d853eef63916aff508c0a30bfc427352cc92ee4))

## [0.41.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.40.1...nix-hermes-v0.41.0) (2026-12-24)


### Features

* **guardrails:** keep scheduled jobs from a chat to prompt, schedule and page ([#338](https://github.com/jpe-nix/nix-hermes/issues/338)) ([a07640a](https://github.com/jpe-nix/nix-hermes/commit/a07640a5858787e5a9efd3938e354dd09c8b8721))

## [0.40.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.40.0...nix-hermes-v0.40.1) (2026-12-23)


### Bug Fixes

* **skills:** remove the smart-home skills from this repository ([#334](https://github.com/jpe-nix/nix-hermes/issues/334)) ([b52172b](https://github.com/jpe-nix/nix-hermes/commit/b52172bdaff112879fa2cf69425cbabe34d49d7a))

## [0.40.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.39.1...nix-hermes-v0.40.0) (2026-12-23)


### Features

* **skills:** cover all show lights and leave the plate check to a person ([#332](https://github.com/jpe-nix/nix-hermes/issues/332)) ([428cf58](https://github.com/jpe-nix/nix-hermes/commit/428cf58948a004c1220d7cc3665b1b44516f5993))

## [0.39.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.39.0...nix-hermes-v0.39.1) (2026-12-23)


### Bug Fixes

* **clerk-envelope-guard:** treat text copied from a tool result as the record's words ([#329](https://github.com/jpe-nix/nix-hermes/issues/329)) ([a73b46c](https://github.com/jpe-nix/nix-hermes/commit/a73b46c6de70762f9ce15fc17032e2536977d7d0))

## [0.39.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.38.1...nix-hermes-v0.39.0) (2026-12-23)


### Features

* build a bundle for Jarvis with the smart-home skills ([#326](https://github.com/jpe-nix/nix-hermes/issues/326)) ([e0e6cc4](https://github.com/jpe-nix/nix-hermes/commit/e0e6cc4671dfb869f6ae8637627b14d23818d96e))

## [0.38.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.38.0...nix-hermes-v0.38.1) (2026-12-22)


### Bug Fixes

* **clerk-envelope-guard:** withhold a finished write claim that no tool call backs ([#323](https://github.com/jpe-nix/nix-hermes/issues/323)) ([6f8a0a4](https://github.com/jpe-nix/nix-hermes/commit/6f8a0a4e1401217993d16fe7885a34fad1f34a1e))

## [0.38.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.37.1...nix-hermes-v0.38.0) (2026-12-22)


### Features

* **clerk-envelope-guard:** back every ok reply with tool results of the same turn ([#320](https://github.com/jpe-nix/nix-hermes/issues/320)) ([cd93a63](https://github.com/jpe-nix/nix-hermes/commit/cd93a63281cba5376c2bd3df0c7a70f303909ab2))

## [0.37.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.37.0...nix-hermes-v0.37.1) (2026-12-20)


### Bug Fixes

* **youtrack-bulk:** accept string ids, log upstream failures, pair envelope status with error ([#317](https://github.com/jpe-nix/nix-hermes/issues/317)) ([4a1a7e6](https://github.com/jpe-nix/nix-hermes/commit/4a1a7e6a772cd416f748149ac32ba21d9c3a7a88))

## [0.37.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.36.4...nix-hermes-v0.37.0) (2026-12-20)


### Features

* **youtrack-bulk:** post approval cards in the shared card format ([#314](https://github.com/jpe-nix/nix-hermes/issues/314)) ([600c46f](https://github.com/jpe-nix/nix-hermes/commit/600c46f7cbe730e2e5b9cd8ee0f9f6176a178719))

## [0.36.4](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.36.3...nix-hermes-v0.36.4) (2026-12-19)


### Bug Fixes

* **soul:** offer Splunk or Cribl help when declining out-of-scope requests ([#311](https://github.com/jpe-nix/nix-hermes/issues/311)) ([8205cae](https://github.com/jpe-nix/nix-hermes/commit/8205cae104475f07308e41730bc6af47ebe2d33d))

## [0.36.3](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.36.2...nix-hermes-v0.36.3) (2026-12-19)


### Bug Fixes

* **soul:** make the Splunk specialist decline requests outside its scope ([#308](https://github.com/jpe-nix/nix-hermes/issues/308)) ([bd2ac2c](https://github.com/jpe-nix/nix-hermes/commit/bd2ac2cbe7d81f501684d58182630063627d5a5b))

## [0.36.2](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.36.1...nix-hermes-v0.36.2) (2026-12-19)


### Bug Fixes

* **deps:** bump the ai-llm-prompts input to v1.193.0 ([#302](https://github.com/jpe-nix/nix-hermes/issues/302)) ([905a122](https://github.com/jpe-nix/nix-hermes/commit/905a1228770e40861f11e228b89fd5bb3a1089ca))

## [0.36.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.36.0...nix-hermes-v0.36.1) (2026-12-19)


### Bug Fixes

* **plugins:** read YouTrack settings through the Hermes secret scope ([#303](https://github.com/jpe-nix/nix-hermes/issues/303)) ([b8c74b9](https://github.com/jpe-nix/nix-hermes/commit/b8c74b93fcbafb104a9084d9585b928df64784d9))

## [0.36.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.35.0...nix-hermes-v0.36.0) (2026-12-19)


### Features

* **clerk-envelope-guard:** enforce clerk JSON envelope ([#299](https://github.com/jpe-nix/nix-hermes/issues/299)) ([b430e8c](https://github.com/jpe-nix/nix-hermes/commit/b430e8cc903ef1dde0b3e0907c70bcd1f8696b83))

## [0.35.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.34.0...nix-hermes-v0.35.0) (2026-12-18)


### Features

* **bundle:** export mkBundle and accept extra profile files ([#296](https://github.com/jpe-nix/nix-hermes/issues/296)) ([66e07ca](https://github.com/jpe-nix/nix-hermes/commit/66e07ca8b85a1ceea7d06926dacaedd2becf05c2))

## [0.34.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.33.0...nix-hermes-v0.34.0) (2026-12-14)


### Features

* **youtrack-tools:** create verified issue batches ([#290](https://github.com/jpe-nix/nix-hermes/issues/290)) ([1df7f12](https://github.com/jpe-nix/nix-hermes/commit/1df7f12af5a44016924f74f36df8d9e9498cfcf5))

## [0.33.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.32.0...nix-hermes-v0.33.0) (2026-12-14)


### Features

* **youtrack-bulk:** Slack-approved bulk preview and apply ([#286](https://github.com/jpe-nix/nix-hermes/issues/286)) ([98991b7](https://github.com/jpe-nix/nix-hermes/commit/98991b752bee7cb32d020d912f6ab7ef9d781ad3))

## [0.32.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.31.0...nix-hermes-v0.32.0) (2026-12-14)


### Features

* **youtrack-tools:** add deterministic YouTrack tools ([#287](https://github.com/jpe-nix/nix-hermes/issues/287)) ([41731ed](https://github.com/jpe-nix/nix-hermes/commit/41731ed50e98cdf9a12f7c46d2889b349dfe8f82))
* **youtrack-tools:** deterministic paging, set-parent and remove-link tools ([41731ed](https://github.com/jpe-nix/nix-hermes/commit/41731ed50e98cdf9a12f7c46d2889b349dfe8f82))

## [0.31.0](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.30.1...nix-hermes-v0.31.0) (2026-12-14)


### Features

* add a Splunk specialist bundle output ([#282](https://github.com/jpe-nix/nix-hermes/issues/282)) ([038248a](https://github.com/jpe-nix/nix-hermes/commit/038248afe68b4146bdf33e0e9276d131c424fc30))
* **agent:** qwen-code run j-129c6f3b4957b91b ([038248a](https://github.com/jpe-nix/nix-hermes/commit/038248afe68b4146bdf33e0e9276d131c424fc30))

## [0.30.1](https://github.com/jpe-nix/nix-hermes/compare/nix-hermes-v0.30.0...nix-hermes-v0.30.1) (2026-12-12)


### Bug Fixes

* **github-issues:** read GitHub through the gh wrapper and make the skill read-only ([#278](https://github.com/jpe-nix/nix-hermes/issues/278)) ([c7c939d](https://github.com/jpe-nix/nix-hermes/commit/c7c939d856d84ff2f0b68a81ae005742ffb9b092))

## [0.30.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.29.1...nix-hermes-v0.30.0) (2026-12-06)


### Features

* **agent:** opencode-qwen run j-33b426e2fea794f9 ([398f465](https://github.com/dryvist/nix-hermes/commit/398f465123f13e232ef6bd878b273e30a97d9e7b))


### Bug Fixes

* **flake:** name the current owner for moved inputs ([#272](https://github.com/dryvist/nix-hermes/issues/272)) ([9f755e9](https://github.com/dryvist/nix-hermes/commit/9f755e9e89c245daa94d1f6df23cac7279c15500))
* **flake:** name the current owner for moved inputs ([#273](https://github.com/dryvist/nix-hermes/issues/273)) ([398f465](https://github.com/dryvist/nix-hermes/commit/398f465123f13e232ef6bd878b273e30a97d9e7b))

## [0.29.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.29.0...nix-hermes-v0.29.1) (2026-12-05)


### Bug Fixes

* **checks:** count context budgets with the Qwen4 tokenizer ([#269](https://github.com/dryvist/nix-hermes/issues/269)) ([015fd58](https://github.com/dryvist/nix-hermes/commit/015fd5853eb0f0c11461c29cf26ff032b484adb2))

## [0.29.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.28.0...nix-hermes-v0.29.0) (2026-12-01)


### Features

* **dryvist-guardrails:** trim text before a clerk's JSON reply ([#263](https://github.com/dryvist/nix-hermes/issues/263)) ([1da3a24](https://github.com/dryvist/nix-hermes/commit/1da3a24a00b8dd6ad69be9194cc9c29249f500ff))

## [0.28.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.27.1...nix-hermes-v0.28.0) (2026-11-17)


### Features

* **splunk-monitor:** platform semantics reference for tstats and rest queries ([#256](https://github.com/dryvist/nix-hermes/issues/256)) ([8acdfea](https://github.com/dryvist/nix-hermes/commit/8acdfeaecad233f3c4628b8f863fc6a44c5c9574))

## [0.27.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.27.0...nix-hermes-v0.27.1) (2026-11-12)


### Bug Fixes

* **pepper:** ship only Pepper skills in the Pepper bundle ([#248](https://github.com/dryvist/nix-hermes/issues/248)) ([b62212e](https://github.com/dryvist/nix-hermes/commit/b62212e9f5d6416d84df2eff0521e1a60f22abf6))
* **pepper:** ship only Pepper's own skills in the Pepper bundle ([b62212e](https://github.com/dryvist/nix-hermes/commit/b62212e9f5d6416d84df2eff0521e1a60f22abf6))
* **skills:** rename the docs authoring skill to docs-authoring ([dd0472d](https://github.com/dryvist/nix-hermes/commit/dd0472da344683c685dd9b29b10be942d86a2731))
* **skills:** require kept skills to be directories and list excluded categories ([#249](https://github.com/dryvist/nix-hermes/issues/249)) ([8ae0eb1](https://github.com/dryvist/nix-hermes/commit/8ae0eb1cc5fc90985b9c0b2074403e68f2462b8e))

## [0.27.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.26.0...nix-hermes-v0.27.0) (2026-11-06)


### Features

* **bundle:** add pepper-bundle ([#238](https://github.com/dryvist/nix-hermes/issues/238)) ([ddb38be](https://github.com/dryvist/nix-hermes/commit/ddb38be5dd4ced10a3abcfd47c58b0abce9a2297))

## [0.26.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.25.0...nix-hermes-v0.26.0) (2026-11-04)


### Features

* **agent:** autonomous zcode run j-3db3b8c3c27b03d0 ([#231](https://github.com/dryvist/nix-hermes/issues/231)) ([af91e6e](https://github.com/dryvist/nix-hermes/commit/af91e6e819aa884682b8ae36a3284d3d9d73fefa))
* **agent:** zcode run j-3db3b8c3c27b03d0 ([af91e6e](https://github.com/dryvist/nix-hermes/commit/af91e6e819aa884682b8ae36a3284d3d9d73fefa))

## [0.25.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.24.0...nix-hermes-v0.25.0) (2026-10-28)


### Features

* **plugins:** add dryvist-guardrails pre-tool-call plugin ([#225](https://github.com/dryvist/nix-hermes/issues/225)) ([ee14aaa](https://github.com/dryvist/nix-hermes/commit/ee14aaae314aae32e9a47e0108e754499986b71b))

## [0.24.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.23.0...nix-hermes-v0.24.0) (2026-10-24)


### Features

* bundle the voice-learn skill ([#219](https://github.com/dryvist/nix-hermes/issues/219)) ([c2fa366](https://github.com/dryvist/nix-hermes/commit/c2fa366040c0b172b7f51d533b850d46982503d5))

## [0.23.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.22.0...nix-hermes-v0.23.0) (2026-10-23)


### Features

* **splunk-monitor:** add UniFi gateway log guidance ([#216](https://github.com/dryvist/nix-hermes/issues/216)) ([8ec3d7f](https://github.com/dryvist/nix-hermes/commit/8ec3d7fad71431e3f939bd68e94da0c25b25497f))

## [0.22.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.21.0...nix-hermes-v0.22.0) (2026-10-17)


### Features

* **skills:** open Hermes doc PRs ready with human:review instead of as drafts ([#203](https://github.com/dryvist/nix-hermes/issues/203)) ([406d9c5](https://github.com/dryvist/nix-hermes/commit/406d9c5c3b13e0bc0e785b9e2b1e68a91ced003d))

## [0.21.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.20.1...nix-hermes-v0.21.0) (2026-10-13)


### Features

* **bundle:** lean SOUL, context limits data file, and real-tokenizer budget check ([#195](https://github.com/dryvist/nix-hermes/issues/195)) ([466661c](https://github.com/dryvist/nix-hermes/commit/466661c57d194bd3cad440d62c6ebb563ab45b37))

## [0.20.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.20.0...nix-hermes-v0.20.1) (2026-10-11)


### Bug Fixes

* **skills:** update the private docs repository name ([#183](https://github.com/dryvist/nix-hermes/issues/183)) ([15fe512](https://github.com/dryvist/nix-hermes/commit/15fe512eba783423ea5133a77a9d78656c7e0445))

## [0.20.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.19.0...nix-hermes-v0.20.0) (2026-10-09)


### Features

* **zammad-incidents:** file incidents through a search-then-append-or-create helper ([b64c8cb](https://github.com/dryvist/nix-hermes/commit/b64c8cbd8a0da1f8e1c47e9bd18bd10e74981e5c))
* **zammad-incidents:** file incidents through a search-then-append-or-create helper ([fcfadb7](https://github.com/dryvist/nix-hermes/commit/fcfadb74c9b974d5a409adadfbe7c0fe3872b18e))

## [0.19.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.18.0...nix-hermes-v0.19.0) (2026-10-05)


### Features

* **hermes:** bundle monitoring-first skill ([#135](https://github.com/dryvist/nix-hermes/issues/135)) ([b13c5ba](https://github.com/dryvist/nix-hermes/commit/b13c5ba9e651c2d1bd9bbfad33fb629604d66b34))

## [0.18.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.17.1...nix-hermes-v0.18.0) (2026-10-03)


### Features

* **skills:** PR-review and repo-crawl skills for the Hermes PR agent ([#120](https://github.com/dryvist/nix-hermes/issues/120)) ([ebe25a2](https://github.com/dryvist/nix-hermes/commit/ebe25a2e7e9a7adf530adc0a42ffece04e057869))

## [0.17.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.17.0...nix-hermes-v0.17.1) (2026-10-02)


### Bug Fixes

* **flake:** track branches for owned inputs ([#113](https://github.com/dryvist/nix-hermes/issues/113)) ([2f453d1](https://github.com/dryvist/nix-hermes/commit/2f453d161bf10374ebd25c869e75d18e15cea31e))

## [0.17.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.16.0...nix-hermes-v0.17.0) (2026-09-19)


### Features

* **bundle:** ship the agentsmd always-on rules into SOUL.md ([#92](https://github.com/dryvist/nix-hermes/issues/92)) ([78f7cf0](https://github.com/dryvist/nix-hermes/commit/78f7cf08445a803da21e8e63fe5f205e0bc0992d))
* **skills:** allowlist openbao-secrets, drop dead delegate-to-router ([#93](https://github.com/dryvist/nix-hermes/issues/93)) ([495d78b](https://github.com/dryvist/nix-hermes/commit/495d78b0f925b1e641b350ade1d807c88dd75b4e))

## [0.16.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.15.1...nix-hermes-v0.16.0) (2026-09-12)


### Features

* **zammad-incidents:** typed tickets with per-type closure rules ([#86](https://github.com/dryvist/nix-hermes/issues/86)) ([5b8434a](https://github.com/dryvist/nix-hermes/commit/5b8434a109547ad4136414282f18dbeea9a21140))

## [0.15.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.15.0...nix-hermes-v0.15.1) (2026-09-05)


### Bug Fixes

* **agents:** restore the trailing newline on AGENTS.md ([#80](https://github.com/dryvist/nix-hermes/issues/80)) ([3e03350](https://github.com/dryvist/nix-hermes/commit/3e03350a05c2dc699bca84fd3d9b225b271170a8))

## [0.15.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.14.0...nix-hermes-v0.15.0) (2026-08-23)


### Features

* **skills:** add dryvist/self-audit self-correction loop skill ([#73](https://github.com/dryvist/nix-hermes/issues/73)) ([9837051](https://github.com/dryvist/nix-hermes/commit/9837051082994f0a0745fcd170111731ca972f06))

## [0.14.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.13.0...nix-hermes-v0.14.0) (2026-08-15)


### Features

* **skills:** adopt github-code-search into the Hermes bundle ([#68](https://github.com/dryvist/nix-hermes/issues/68)) ([f1bb65d](https://github.com/dryvist/nix-hermes/commit/f1bb65d23a9d97398293d2ccea18ef5514f31afc))

## [0.13.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.12.0...nix-hermes-v0.13.0) (2026-08-13)


### Features

* bundle Browser Use skill for Hermes ([#63](https://github.com/dryvist/nix-hermes/issues/63)) ([8fab163](https://github.com/dryvist/nix-hermes/commit/8fab163625cc12ec1787bdfda17230fbe018ab95))


### Bug Fixes

* **renovate:** track flake inputs pinned to an explicit revision ([#61](https://github.com/dryvist/nix-hermes/issues/61)) ([f4c04b5](https://github.com/dryvist/nix-hermes/commit/f4c04b51b69213ee595bbff3c608e9425455ee47))

## [0.12.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.11.0...nix-hermes-v0.12.0) (2026-08-06)


### Features

* **bundle:** build a bundle per agent, and add donna-bundle ([#54](https://github.com/dryvist/nix-hermes/issues/54)) ([0f64c92](https://github.com/dryvist/nix-hermes/commit/0f64c92d29becb65328091f315c2bdaccd3ffa26))

## [0.11.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.10.0...nix-hermes-v0.11.0) (2026-08-05)


### Features

* **ci:** relock the whole flake into a single pull request ([#50](https://github.com/dryvist/nix-hermes/issues/50)) ([255bc19](https://github.com/dryvist/nix-hermes/commit/255bc19a535196c0d81e585b07c0e6934e1e12a1))

## [0.10.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.9.0...nix-hermes-v0.10.0) (2026-08-05)


### Features

* repin ai-llm-prompts to pick up the Hermes output contract ([#46](https://github.com/dryvist/nix-hermes/issues/46)) ([c01d118](https://github.com/dryvist/nix-hermes/commit/c01d118507d8da71fcf065cb03e27079839ad4ec))

## [0.9.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.8.0...nix-hermes-v0.9.0) (2026-08-02)


### Features

* **skills:** add docs-authoring skill ([#38](https://github.com/dryvist/nix-hermes/issues/38)) ([e5e6ccc](https://github.com/dryvist/nix-hermes/commit/e5e6cccde156acc69777b531556b772f997e5ef9))

## [0.8.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.7.0...nix-hermes-v0.8.0) (2026-07-30)


### Features

* **ci:** refresh nixpkgs channel pin on a schedule ([#33](https://github.com/dryvist/nix-hermes/issues/33)) ([bee0ced](https://github.com/dryvist/nix-hermes/commit/bee0cedfcb35aa0c14a82964c64ee034a5aa664d))

## [0.7.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.6.0...nix-hermes-v0.7.0) (2026-07-28)


### Features

* **skills:** add hardware/disk-failure lens to splunk-monitor ([#29](https://github.com/dryvist/nix-hermes/issues/29)) ([f0bfb44](https://github.com/dryvist/nix-hermes/commit/f0bfb44fc09ae848441aade064eee4a4ef923c1e))

## [0.6.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.5.1...nix-hermes-v0.6.0) (2026-07-19)


### Features

* consume central Hermes prompts (commit-pinned ai-llm-prompts input) ([#25](https://github.com/dryvist/nix-hermes/issues/25)) ([c9f9a67](https://github.com/dryvist/nix-hermes/commit/c9f9a679fb897e872efdc338b90f132618dcc401))

## [0.5.1](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.5.0...nix-hermes-v0.5.1) (2026-07-19)


### Bug Fixes

* **soul:** sync hermes-variant with the canonical ai-llm-prompts surface ([#22](https://github.com/dryvist/nix-hermes/issues/22)) ([a0deff6](https://github.com/dryvist/nix-hermes/commit/a0deff6b672af16b5ea6f1daf08924a108544357))

## [0.5.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.4.0...nix-hermes-v0.5.0) (2026-07-19)


### Features

* **skills:** openrouter-models — discovery, budgeted escalation, request lane ([#19](https://github.com/dryvist/nix-hermes/issues/19)) ([8de5c7f](https://github.com/dryvist/nix-hermes/commit/8de5c7f1c6feebf300722fe5ea70b26a9b4c87bb))

## [0.4.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.3.0...nix-hermes-v0.4.0) (2026-07-16)


### Features

* **soul:** declare router model-fabric access incl. OpenRouter aliases ([#13](https://github.com/dryvist/nix-hermes/issues/13)) ([1dbcc57](https://github.com/dryvist/nix-hermes/commit/1dbcc57785eeb823fcf44635404426291a1cc05c))

## [0.3.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.2.0...nix-hermes-v0.3.0) (2026-07-16)


### Features

* **skills:** harden zammad-incidents dedup, severity map, auto-close ([#6](https://github.com/dryvist/nix-hermes/issues/6)) ([be90c11](https://github.com/dryvist/nix-hermes/commit/be90c111f6135586ef2f5c5dae7f2094fdfeb6b7))


### Bug Fixes

* **skills:** splunk-monitor must never pass an app parameter ([#5](https://github.com/dryvist/nix-hermes/issues/5)) ([3e51f26](https://github.com/dryvist/nix-hermes/commit/3e51f2628d27826b387cec6bc936c798c1f0967e))

## [0.2.0](https://github.com/dryvist/nix-hermes/compare/nix-hermes-v0.1.0...nix-hermes-v0.2.0) (2026-07-16)


### Features

* hermes-bundle flake — skills + composed SOUL persona ([f381837](https://github.com/dryvist/nix-hermes/commit/f3818375c385095fb8cca21e47bbd99b2bfeba41))


### Bug Fixes

* **ci:** pass the org release App key to the reusable release-please workflow ([945fa1e](https://github.com/dryvist/nix-hermes/commit/945fa1e194a976f7df16bd004ddd56d558d86bb6))
