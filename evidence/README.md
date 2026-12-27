# Records of test runs

`secret-scan.json` lists the places in the project's own files that a secret scanner reported and that were checked by hand: public checksums, not secrets. `scripts/check_secrets.py` compares new findings with this list.

The raw records of older builds and test runs are not in the repository. They contain only folder names of build computers, long package lists and test output. They are part of the archive `proteus-relay-0.1.3.zip`, in the folder `evidence/`. The results are summarized in [verification](../docs/VERIFICATION.md).
