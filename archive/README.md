# Historical project records

These records preserve the text and original paths from [revision `aca0644ea23e7a4b18427758a5e18ed09e2d5e37`](https://github.com/Jon-275/datacenter-cloud-model/tree/aca0644ea23e7a4b18427758a5e18ed09e2d5e37). Each copy adds a `.txt` suffix because its relative links belong to that revision. The links below open the originals in context.

| Original path | Reason for archiving |
| --- | --- |
| [docs/development/contribution-plan.md](https://github.com/Jon-275/datacenter-cloud-model/blob/aca0644ea23e7a4b18427758a5e18ed09e2d5e37/docs/development/contribution-plan.md) | The rollout is complete. The UX lead retains the outstanding historical scorecard. |
| [docs/development/candidate-reconciliation.md](https://github.com/Jon-275/datacenter-cloud-model/blob/aca0644ea23e7a4b18427758a5e18ed09e2d5e37/docs/development/candidate-reconciliation.md) | The comparison explains the v0.5.0 changes. The [audit tests](../tests/test_audit_workbook.py) retain the regression cases. |
| [docs/development/desktop-verification.md](https://github.com/Jon-275/datacenter-cloud-model/blob/aca0644ea23e7a4b18427758a5e18ed09e2d5e37/docs/development/desktop-verification.md) | The ledger covers earlier builds. The IT owner records current desktop qualification separately for each workbook digest. |

## Verify and restore

Run the following from the repository root. It restores the three files under their original paths in a temporary directory and verifies the [SHA-256 inventory](SHA256SUMS.txt). It leaves the working tree unchanged.

```sh
restored="$(mktemp -d)"
mkdir -p "$restored/docs/development"
for file in archive/docs/development/*.md.txt; do
    path="${file#archive/}"
    cp "$file" "$restored/${path%.txt}"
done
(cd "$restored" && shasum -a 256 -c -) < archive/SHA256SUMS.txt
```

With the source revision available locally, run `python -m unittest tests.test_historical_archive` to compare each record against Git and resolve its original relative links and bookmarks. The digest check also works without Git history. Keep private workbooks, deal evidence and participant details outside this archive.
