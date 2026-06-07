# diskrep-cli

diskrep walks a directory tree and reports how much space each top-level
directory occupies. Only regular files are counted, symlinks are skipped, and
unreadable paths are ignored rather than aborting the run.

```sh
python src/diskrep.py /var --top 15 --min-mb 100
```

Rows are printed largest first. Add `--json` for machine-readable output and
`--db snapshot.sqlite` to keep a per-root snapshot you can read back later.
Tests: `python -m unittest discover -s tests`.
