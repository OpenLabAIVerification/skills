# Contributing

Two kinds of contribution: an OLAV skill, written and kept in this repository, or an entry in the curated list, pointing at a skill that lives elsewhere.

## Add or improve an OLAV skill

1. **Start from real work.** Bring a task someone in the lab did at least twice, with its inputs and result. Open an issue first if you are unsure whether it belongs here.
2. **Write it** with the `write-a-skill` skill, or by hand from `skills/write-a-skill/assets/SKILL-template.md`. Read [the bar](README.md#the-bar) before you start.
3. **Try it** on the real case in a fresh agent session without the skill first, then with it, and fix what it still gets wrong. In Claude Code, you can load this repository locally with `claude --plugin-dir .`.
4. **Check it:**

   ```bash
   python3 scripts/validate.py
   python3 -m unittest discover -s tests
   ```

5. **Open a pull request** with a row in the README table and a line in `CHANGELOG.md`. In the description, say what the skill produced on the real case and what you changed after trying it.

## Propose a curated skill

An outside skill belongs on the list when it is:

- **relevant** to verification work: formal methods, cryptography, security review, hardware and systems measurement, research and its write-up, or the engineering discipline behind them;
- **public and maintained**, with a license you can name;
- **specific**: link to the skill's own folder, not just the repository;
- **described from its source**: the line in the README paraphrases the skill's own `SKILL.md` description, which you read.

Add one line under the right heading, in the format the list already uses, run `python3 scripts/validate.py --check-urls`, and say in the pull request when you read the source.

## Review

A maintainer checks the bar, reads the skill or the source of the curated entry, and runs the checks. Skills that judge or produce work are tried on one more case before merge.

## License

By contributing, you agree that your contribution is licensed under [Apache-2.0](LICENSE).
