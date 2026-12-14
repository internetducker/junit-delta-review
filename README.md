# junit-delta-review

[中文说明](README.zh-CN.md) · [Changes](CHANGELOG.md) · [CI](https://github.com/internetducker/junit-delta-review/actions)

A Python CLI for maintainers who need to spot a new test failure even when the total failure count stays flat. Compare two JUnit XML files or directories offline, write Markdown or JSON, and fail a pull request check on regressions. No runtime dependencies, credentials or API calls.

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

## Parallel test jobs

Collect XML artifacts from each revision into its own directory. Keep unrelated XML and stale runs outside those directories.

```sh
python junit_delta.py reports/main/ reports/pr/ --strict
python junit_delta.py reports/main/ reports/pr/ --json > changes.json
```

File names and shard order can change. Each side can be a single file or a directory. Directories are searched recursively for .xml files, ignoring case. Empty suites are allowed alongside populated suites. Each side needs at least one named case and has a combined 32 MiB input budget. A malformed file or duplicate test identity stops the comparison. Compare separate operating systems independently if they run the same tests.

To reproduce a regression with real pytest output, install pytest in a development environment and run `python examples/pytest_demo.py`. It generates four temporary XML reports, verifies that test_cold was fixed and test_warm broke, then cleans up. The demo returns 0 when the comparator correctly returns 1.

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

Use UTF-8 with a testsuite or testsuites root. Namespaces are allowed. Identity is the exact pair of classname and name, with an empty default class. Repeated identities, DTDs and symlinked XML files are rejected. A rename looks like removal plus addition. Direct child markers take precedence in the order error, failure, skipped. Other extensions, suite counters and retry metadata are ignored. This tool cannot determine causality or flakiness.

## Project status

Developed with Codex. The fixtures use synthetic cases. Contributions with sanitized reports from other runners are welcome, especially retry examples. See [contributing](CONTRIBUTING.md) and [security](SECURITY.md). MIT licensed.
