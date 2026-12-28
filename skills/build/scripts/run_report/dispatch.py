from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

_FIELD_LINE = re.compile(r"^(ROLE|WORKDIR|PLAN|TASK|SCOPE|PART|DIFF):(.*)$", re.MULTILINE)
# FINDINGS is the last field of a block, and its text may run over several lines
# that look like fields.
_FINDINGS_LINE = re.compile(r"^FINDINGS:", re.MULTILINE)
_ONE_TASK = re.compile(r"(?:Task )?(\d+[a-z]?)")
_PLAN_REVIEWER = "plan-reviewer"


class Role(Enum):
    FIRST_BUILD = auto()
    FIX_ROUND = auto()
    FIRST_REVIEW = auto()
    RE_REVIEW = auto()
    BRANCH_REVIEW = auto()
    OTHER = auto()


_ROLES_BY_NAME_AND_FINDINGS = {
    ("builder", False): Role.FIRST_BUILD,
    ("builder", True): Role.FIX_ROUND,
    ("reviewer", False): Role.FIRST_REVIEW,
    ("reviewer", True): Role.RE_REVIEW,
}


@dataclass(frozen=True)
class DispatchBlock:
    plan: Path
    role: Role
    task: str | None
    workdir: Path | None
    commit_range: str | None
    is_plan_review: bool = False
    part: str | None = None

    @property
    def unit(self) -> str | None:
        """What a review of this block covers."""
        return f"part {self.part}" if self.part else self.task

    @classmethod
    def parse(cls, prompt: str) -> DispatchBlock | None:
        header, *findings = _FINDINGS_LINE.split(prompt, maxsplit=1)
        fields = {name: value.strip() for name, value in _FIELD_LINE.findall(header)}
        if not fields.get("PLAN"):
            return None
        named_task = _ONE_TASK.fullmatch(fields.get("TASK", ""))
        workdir = fields.get("WORKDIR")
        return cls(
            plan=Path(fields["PLAN"]),
            role=_role_of(fields, "".join(findings).strip()),
            task=named_task[1] if named_task else None,
            workdir=Path(workdir) if workdir else None,
            commit_range=fields.get("DIFF") or None,
            is_plan_review=fields.get("ROLE") == _PLAN_REVIEWER,
            part=fields.get("PART") or None,
        )


def _role_of(fields: Mapping[str, str], findings: str) -> Role:
    if fields.get("SCOPE") == "branch":
        return Role.BRANCH_REVIEW
    key = (fields.get("ROLE"), bool(findings))
    return _ROLES_BY_NAME_AND_FINDINGS.get(key, Role.OTHER)
