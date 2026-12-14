# Changelog

## 0.1.2

- README rewritten to say what ORC does, show an example that runs with no model, and state
  what is and is not measured. This is the first release whose PyPI page shows it.
- Documentation site rewritten against the code: examples now run, the reputation and cooldown
  rules match the Arena, and claims about production use, proven reliability and unlimited
  prompts are gone.
- Examples, docstrings and docs name `claude-opus-5-5` instead of retired Claude model IDs.
- `orc.__version__` now matches the package version (it said 0.1.0).
- The README shows its images through absolute `raw.githubusercontent.com` URLs, so they render
  on PyPI.
- Added a publish workflow that uploads to PyPI by Trusted Publishing on a `v*` tag.
- The docs deploy builds with `mkdocs --strict`.
- Not changed: `ArenaConfig.leadership_decay_rate` and `min_trials_for_leadership` are still not
  read by the Arena, and `Warchief.command()` still only keeps a list.

## 0.1.1

- Package on PyPI; no changelog was kept for this release.
