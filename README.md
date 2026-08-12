# RepoPreflight

RepoPreflight is a small local CLI that scans a repository for potentially leaked secrets before a commit or release.

It skips `.git`, `node_modules`, `.venv`, `dist`, and `build` directories.

## Supported secret types

| Rule ID | Detects | Severity |
| --- | --- | --- |
| `generic-api-key` | `API_KEY`, `API_TOKEN`, and `SECRET_KEY` assignments | high |
| `openai-api-key` | OpenAI API keys | critical |
| `github-personal-access-token` | GitHub personal access tokens | critical |
| `aws-access-key-id` | AWS access key IDs | critical |

RepoPreflight reports potential secrets based on recognizable formats. Review each finding before removing or rotating a credential.

## Repository health checks

RepoPreflight also checks the repository root for common project metadata:

- README: `README.md`, `README.rst`, `README.txt`, or `README`
- License: `LICENSE`, `LICENSE.md`, `LICENSE.txt`, or `COPYING`
- `.gitignore`

Missing health files are reported as warnings. They do not change the process exit code; only detected secrets currently cause exit code `1`.

## Configuration

An optional `.repopreflight.yml` file at the repository root can disable health checks, make missing items fail the preflight, and add ignored paths:

```yaml
health:
  readme: true
  license:
    enabled: false
  gitignore:
    enabled: true
    severity: fail

ignore:
  - fixtures/
  - examples/generated/
  - local-config.txt
```

Available health checks are `readme`, `license`, and `gitignore`. Each accepts a boolean or an `enabled`/`severity` mapping. Supported severities are `warning` and `fail`; a missing item at `fail` severity makes the command exit with code `1`.

Without this file, all health checks remain enabled at `warning` severity. Built-in ignored directories continue to apply alongside custom paths. Invalid configuration is reported as an error and stops the scan.

## Requirements

- Python 3.9 or newer

## Install locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

## Usage

```powershell
repopreflight C:\path\to\repository
```

You can also run it without installing the console script:

```powershell
$env:PYTHONPATH = "src"
python -m repopreflight C:\path\to\repository
```

Output is grouped into secret and repository-health sections. Secret findings are printed as `path:line: rule-id [severity]`:

```text
.env:3: generic-api-key [high]
```

The command exits with code `1` when it finds a potential secret and `0` when the repository is clean.

## GitHub Actions

During development and pre-release, another repository can run RepoPreflight with:

```yaml
name: RepoPreflight

on:
  pull_request:
  push:
    branches:
      - main

permissions:
  contents: read

jobs:
  repopreflight:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v7

      - name: Run RepoPreflight
        uses: shuyihan8-beep/RepoPreflight@main
```

`@main` is the development/pre-release reference; a stable GitHub Action release has not been published yet. When the Action scans the repository root, its `.repopreflight.yml` configuration is loaded automatically.

## Tests

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```
