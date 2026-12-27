# Contributing

Thank you for looking at the project. It is a research prototype that is maintained in spare time, so answers can take a while.

**Security problems do not belong into issues or pull requests.** See the [security policy](SECURITY.md#report-a-vulnerability).

## Look around

Start with the [README](README.md), then [architecture](docs/ARCHITECTURE.md) and [components](docs/COMPONENTS.md). To try the program without any risk, use the [quick start](README.md#quick-start-on-one-linux-computer) or the [lab guide](docs/LAB_TESTING.md).

## Report an error

1. Look into the [known limitations](SECURITY.md#known-limitations), [troubleshooting](docs/TROUBLESHOOTING.md) and the existing issues.
2. Open an issue with the form **Bug report**: version, system, exact steps, complete message, what you expected.
3. Remove passwords, unlock codes, tokens, profile files, private keys, names and addresses.

Reports about UPGen or Proteus themselves belong to [UPGen](https://github.com/unblockable/upgen) and [Proteus](https://github.com/unblockable/proteus).

## Correct a document

Small corrections can go directly into a pull request. Please keep these rules:

* Write what the program does, not what it is meant to do. Try every command before you add it.
* Do not write that the relay is secure, anonymous, undetectable, audited or ready for production.
* Short sentences and plain words. Explain a technical term where it appears first.
* One fact in one place. Link to it from other pages.
* A new picture must show the real program. Remove codes, names and addresses, and say in `docs/assets/README.md` how it was made.
* `python3 .github/scripts/check_docs.py` must report no errors.

## Change the program

Please open an issue **before** you write more than a small correction. New functions are not planned at the moment. Correct behavior, tests and documents come first.

1. Set up the [development environment](docs/DEVELOPMENT.md#set-up) and create a branch from `main`.
2. Follow the [rules for changes](docs/DEVELOPMENT.md#rules-for-changes). The most important ones: old and new versions must work together, `vendor/` stays unmodified, a correction comes with a test that fails without it.
3. Run the [tests](docs/DEVELOPMENT.md#tests).
4. Update documents and [changelog](CHANGELOG.md).
5. Open a pull request, one topic each. Say what you tested, on which system, and what you did **not** test.

Commit messages: a short line that says what changes, then the reason if it is not obvious.

## Rights

Contribute only what you wrote yourself or are allowed to pass on, and name the origin of foreign parts. Your contribution comes under the license of the project; see the [license section](README.md#license) of the README. As long as no license has been chosen there, please send only reports and small corrections.
