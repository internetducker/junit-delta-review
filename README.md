# junit-delta-review

A Python CLI for maintainers who need to spot a new test failure even when the total failure count stays flat. It compares two JUnit XML files offline, writes Markdown or JSON, and can fail a pull request check. No runtime dependencies, credentials or API calls.

## Try the fixture

From the repository root with Python 3.10+ run

```sh
python junit_delta.py examples/base.xml examples/head.xml
```

Both reports have two broken tests. This command intentionally exits 1 because a previously passing test fails.

| Test | Baseline | Current | Classification |
|---|---|---|---|
| Cache.cold | passed | failed | regression |
| Cache.warm | failed | passed | fixed |
| Store.save | error | failed | persistent |
| Store.load | passed | skipped | newly skipped |

For a local install run `python -m pip install .`, then `junit-delta before.xml after.xml --json`. Use `python -m unittest -v` to run the tests from the checkout.

## Check policy

- Exit 0 means no new failures. Existing failures remain visible. Added passing tests and resumed tests are listed too.
- Exit 1 means a new failure or error, including one on a new test. With `--strict`, missing and newly skipped tests also block the check. A missing or skipped failure never counts as fixed.
- Exit 2 means invalid arguments or unreadable, ambiguous or unsupported reports.
- Markdown shows up to 20 rows per group. Change this with `--limit 5`. JSON includes every changed or still failing case. An absent side is null.

## GitHub Actions step

Generate both reports in earlier steps using comparable test selections, then append the diff to the job summary. Use a trusted checkout of the comparator.

```yaml
- name: Compare JUnit reports
  if: always()
  shell: bash
  run: python -X utf8 junit_delta.py before.xml after.xml --strict >> "$GITHUB_STEP_SUMMARY"
```

## Input contract

Each UTF-8 file must contain at least one named testcase under a testsuite or testsuites root. Namespaces are allowed. Identity is the exact pair of classname and name, with an empty default class. Repeated identities, DTDs and files over 32 MiB are rejected. A rename looks like removal plus addition. Direct child markers take precedence in the order error, failure, skipped. Other extensions, suite counters and retry metadata are ignored. This tool cannot determine causality or flakiness.

## Project status

Initial implementation developed with Codex. The examples are synthetic. Next steps are fixtures from multiple test runners and explicit retry handling. See [contributing](CONTRIBUTING.md) and [security](SECURITY.md). MIT licensed.
