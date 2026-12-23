{
  pkgs,
  hermesBundle,
  donnaBundle,
  jarvisBundle,
  splunkBundle,
}:

let
  tokenizerRevision = "4d0d781bd280aa98bddad170406e1837d10f01ce";
  tokenizerModel = pkgs.fetchurl {
    url = "https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ6e-mtp/resolve/${tokenizerRevision}/tiktoken.model";
    hash = "sha256-CWKnBeMbvkoifv0oAXJArZc3ilrrFuoPoLgYBI3acxU=";
  };
  tokenizerPython = pkgs.python3.withPackages (pythonPackages: [ pythonPackages.tiktoken ]);
  counter = ./context-budget.py;
in
{
  context-budget = pkgs.runCommand "context-budget" { nativeBuildInputs = [ tokenizerPython ]; } ''
    set -euo pipefail
    status=0
    ${tokenizerPython}/bin/python ${counter} --tokenizer ${tokenizerModel} --bundle ${hermesBundle} --name hermes || status=1
    ${tokenizerPython}/bin/python ${counter} --tokenizer ${tokenizerModel} --bundle ${donnaBundle} --name donna || status=1
    ${tokenizerPython}/bin/python ${counter} --tokenizer ${tokenizerModel} --bundle ${jarvisBundle} --name jarvis || status=1
    ${tokenizerPython}/bin/python ${counter} --tokenizer ${tokenizerModel} --bundle ${splunkBundle} --name splunk-specialist || status=1
    [ "$status" -eq 0 ]
    touch "$out"
  '';

  context-budget-fixture =
    pkgs.runCommand "context-budget-fixture" { nativeBuildInputs = [ tokenizerPython ]; }
      ''
        set -euo pipefail
        mkdir -p fixture
        cp ${hermesBundle}/limits.json fixture/limits.json
        ${tokenizerPython}/bin/python ${counter} \
          --tokenizer ${tokenizerModel} \
          --limits fixture/limits.json \
          --make-oversized-fixture fixture/SOUL.md
        if ${tokenizerPython}/bin/python ${counter} --tokenizer ${tokenizerModel} --bundle fixture --name fixture > fixture/output.log 2>&1; then
          echo "context-budget accepted an oversized synthetic SOUL.md" >&2
          exit 1
        fi
        grep -q 'exceeds soul_base_max_tokens' fixture/output.log || {
          cat fixture/output.log >&2
          echo "context-budget fixture failed for a reason other than the base token budget" >&2
          exit 1
        }
        touch "$out"
      '';
}
