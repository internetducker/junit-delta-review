# Changelog

## 0.2.0

- Compare directories of XML shards or mix a file with a directory. The 32 MiB limit applies to each side in aggregate.
- Identify both source files when shards contain the same test identity.
- Emit UTF-8 from both CLI entry points. XML files that are symbolic links are now rejected.
- Add a reproducible pytest integration demo and a Chinese guide.

## 0.1.0

- Compare individual reports, group changes in Markdown and export JSON.
- Fail on regressions with optional strict checks for missing and newly skipped cases.
