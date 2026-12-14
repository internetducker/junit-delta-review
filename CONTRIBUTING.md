# Contributing

Run `python -m unittest -v` from the repository root. For a parser bug, include a minimal sanitized pair of XML files, the runner version and the expected exit status. For policy changes, add a regression test and explain the effect on existing CI jobs. Keep runtime dependencies in the Python standard library.

Useful first contributions include a nested-suite fixture, a test for renamed cases, or a documented example from a second runner. Please remove private paths and log output from fixtures.
