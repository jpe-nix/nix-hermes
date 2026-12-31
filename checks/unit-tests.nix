# The Python unit tests of the skills and the plugins.
{ pkgs }:
{
  # Every skill's tests/test_*.py, run against the source tree.
  skill-tests = pkgs.runCommand "skill-tests" { nativeBuildInputs = [ pkgs.python3 ]; } ''
    for d in ${../data/skills/dryvist}/*/tests; do
      (cd "$d" && python3 -m unittest discover -s . -p 'test_*.py') || exit 1
    done
    touch $out
  '';

  plugin-tests =
    pkgs.runCommand "plugin-tests"
      { nativeBuildInputs = [ (pkgs.python3.withPackages (ps: [ ps.pillow ])) ]; }
      ''
        python3 -m unittest discover -s ${../plugins/dryvist-guardrails}/tests -p 'test_*.py'
        python3 -m unittest discover -s ${../plugins/clerk-envelope-guard}/tests -p 'test_*.py'
        python3 -m unittest discover -s ${../plugins/cron-evidence-guard}/tests -p 'test_*.py'
        python3 -m unittest discover -s ${../plugins/youtrack-bulk}/tests -p 'test_*.py'
        python3 -m unittest discover -s ${../plugins/youtrack-tools}/tests -p 'test_*.py'
        python3 -m unittest discover -s ${../plugins/curtain-tools}/tests -p 'test_*.py'
        touch $out
      '';
}
