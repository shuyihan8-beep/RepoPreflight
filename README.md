# RepoPreflight

RepoPreflight is a lightweight preflight checker for repositories. It detects potentially leaked credentials and repository hygiene problems before commit, merge, or release. Run it locally or as a reusable GitHub Action.

## Features

- Detect common leaked credentials
- Check for README, LICENSE, and `.gitignore`
- Support project-specific `.repopreflight.yml` configuration
- Configure warning or fail policies for health checks
- Ignore additional project paths
- Provide CLI-friendly exit codes
- Run through GitHub Actions

## Quick start

Install directly from GitHub and scan the current repository:

```bash
python -m pip install git+https://github.com/shuyihan8-beep/RepoPreflight.git
repopreflight .
```

RepoPreflight requires Python 3.9 or newer.

## Development installation

```bash
git clone https://github.com/shuyihan8-beep/RepoPreflight.git
cd RepoPreflight
python -m pip install -e .
repopreflight .
```

## Supported secret types

| Rule ID | Detects | Severity |
| --- | --- | --- |
| `generic-api-key` | `API_KEY`, `API_TOKEN`, and `SECRET_KEY` assignments | high |
| `openai-api-key` | OpenAI API keys | critical |
| `github-personal-access-token` | GitHub personal access tokens | critical |
| `aws-access-key-id` | AWS access key IDs | critical |

RepoPreflight reports potential secrets based on recognizable formats. Review each finding before acting on it.

## Repository health checks

RepoPreflight checks the repository root for common project metadata:

- README: `README.md`, `README.rst`, `README.txt`, or `README`
- License: `LICENSE`, `LICENSE.md`, `LICENSE.txt`, or `COPYING`
- `.gitignore`

Missing health files are warnings by default. They do not block the command unless configured with `fail` severity.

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

Available health checks are `readme`, `license`, and `gitignore`. Each accepts a boolean or an `enabled`/`severity` mapping. Supported severities are `warning` and `fail`.

Without this file, all health checks remain enabled at `warning` severity. Built-in ignored directories continue to apply alongside custom paths. Invalid configuration stops the scan with a clear error.

## Output and exit codes

Secret findings are printed as `path:line: rule-id [severity]`:

```text
.env:3: generic-api-key [high]
```

| Exit code | Meaning |
| --- | --- |
| `0` | Pass, including health warnings only |
| `1` | Blocking secret or fail-level health finding |
| `2` | Configuration error |

These exit codes allow RepoPreflight to work naturally in local scripts and CI pipelines.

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

## Security

RepoPreflight detects potential credentials but does not revoke or rotate them. If a real credential has already been committed or published, revoke or rotate it promptly and handle the exposed repository history appropriately.

## Tests

```bash
python -m unittest discover -s tests -v
```
