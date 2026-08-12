import re
from dataclasses import dataclass
from typing import Pattern


@dataclass(frozen=True)
class Rule:
    id: str
    description: str
    severity: str
    pattern: Pattern[str]


RULES = (
    Rule(
        id="generic-api-key",
        description="Generic API key, API token, or secret key assignment",
        severity="high",
        pattern=re.compile(
            r"^\s*(?:export\s+)?(?:API_KEY|API_TOKEN|SECRET_KEY)\s*=\s*"
            r"[\"']?(?!(?:TODO|CHANGEME|REPLACE_ME|EXAMPLE|\.\.\.)"
            r"[\"']?\s*(?:#.*)?$)[^\s\"'#]{4,}[\"']?\s*(?:#.*)?$"
        ),
    ),
    Rule(
        id="openai-api-key",
        description="OpenAI API key",
        severity="critical",
        pattern=re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    ),
    Rule(
        id="github-personal-access-token",
        description="GitHub personal access token",
        severity="critical",
        pattern=re.compile(r"\b(?:ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,})\b"),
    ),
    Rule(
        id="aws-access-key-id",
        description="AWS access key ID",
        severity="critical",
        pattern=re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
    ),
)
