<!-- Security problem? Do not open a pull request. Use the Security tab: Report a vulnerability. -->

## What changes, and why

<!-- One topic. Name the issue if there is one: Closes #123 -->

## Tested

<!-- Commands, system, result. Say also what you did NOT test. -->

## Checklist

- [ ] The tests pass: `python -m unittest discover -s tests`
- [ ] Format and style pass: `ruff format --check relay scripts tests` and `ruff check relay scripts tests`
- [ ] Links in the documents are correct: `python3 .github/scripts/check_docs.py`
- [ ] A correction has a test that fails without it
- [ ] Client and server still work with older versions, or the pull request explains why not
- [ ] `vendor/` and `tests/fixtures/` are unchanged
- [ ] Documents and `CHANGELOG.md` say what the program does now
- [ ] No passwords, keys, profile files, names or private addresses in the change
- [ ] I wrote the change myself or may pass it on
