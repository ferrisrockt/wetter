# Contributing

Changes reach `main` through pull requests. A label on the pull request decides whether merging it publishes a new version.

## From change to release

```mermaid
flowchart TD
    branch["Create a branch and push your change"] --> pr["Open a pull request"]
    pr --> check{"Exactly one release label?"}
    check -->|"no"| blocked["Merging is blocked"]
    blocked -->|"set the label"| check
    check -->|"yes"| merge["Merge into main"]
    merge --> which{"Which label?"}
    which -->|"release:none"| done["Done, no new version"]
    which -->|"patch, minor or major"| build["GitHub builds and tests all packages"]
    build -->|"fails"| retry["Nothing is published, the next merge tries again"]
    build -->|"succeeds"| release["GitHub creates the tag and publishes the release"]
```

## Choosing the label

| Label | Version | Use it for |
|---|---|---|
| `release:none` | stays the same | documentation, workflows, anything users do not notice |
| `release:patch` | 1.0.0 → 1.0.1 | fixes |
| `release:minor` | 1.0.0 → 1.1.0 | new features |
| `release:major` | 1.0.0 → 2.0.0 | changes that require users to do something |

Set it under "Labels" on the right-hand side of the pull request. You can change it until you merge. Setting labels requires write access to the repository, so for contributions from outside a maintainer does it.

## Checks on a pull request

- **release label** passes when exactly one release label is set. It is mandatory.
- **lint** checks the scripts and the man pages.
- **test** runs the unit tests on Linux and Windows with the oldest and the newest supported Python.
- **build** builds, installs and runs the packages on Arch, Debian, Fedora, Alpine and Windows.

The checks do not query any weather service. If you change a provider, try it out yourself.

Only the label is mandatory, but all checks should be green before you merge.

Sources and packages must not contain account names or local paths. The checks look for the repository owner's account name and, in the Linux packages, for paths below `/home`.

## How the version is determined

- The last tag is the current version. `__version__` in `src/wetter/__init__.py` is only a placeholder for local builds. All packages read the version from there.
- Before the first release, the version counts from 0.0.0.
- If several pull requests have been merged since the last release, the highest label wins.
- Do not create version tags by hand. A tag alone does not publish anything.

## When something goes wrong

- **The release failed:** See Actions → Release for the reason. After a temporary problem, choose "Re-run all jobs". Otherwise fix it in a new pull request, whose merge also makes up for the failed release.
- **You merged with the wrong label:** If it was `release:none`, start the release by hand. A published version cannot be taken back cleanly, so publish a corrected one instead.
- **Release by hand:** Actions → Release → Run workflow, then choose patch, minor or major.

## Files

| File | Purpose |
|---|---|
| `.github/workflows/release-label.yml` | checks the label |
| `.github/workflows/packages.yml` | checks the scripts, runs the unit tests, builds and tests the packages |
| `.github/workflows/release.yml` | determines the version, creates the tag and publishes the release |
| `.github/scripts/next-version.sh` | works out the next version from the last tag and the labels |
| `.github/scripts/dump-windows.py` | unpacks the Windows packages for the account name check |
| `packaging/set-version.sh` | writes the version into the program |
| `packaging/build.sh` | builds the Linux packages |
| `packaging/windows/build.ps1` | builds the Windows packages |

The label check is mandatory because of the rule "Require release label" under Settings → Rules → Rulesets. It also blocks direct pushes to `main`.
