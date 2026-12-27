from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Case:
    prompt: str
    context: list[str] = field(default_factory=list)
    source: str = "manual"  # "manual" or "generated"


@dataclass
class Rule:
    id: str
    text: str
    test_cases: list[Case] = field(default_factory=list)
    path: Path | None = None

    @classmethod
    def from_file(cls, path: str | Path) -> "Rule":
        path = Path(path)
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return cls.from_dict(data, path=path)

    @classmethod
    def from_dict(cls, data: dict, path: Path | None = None) -> "Rule":
        if "id" not in data or "text" not in data:
            raise ValueError("a rule file needs both 'id' and 'text'")
        cases = []
        for raw in data.get("test_cases", []) or []:
            if isinstance(raw, str):
                cases.append(Case(prompt=raw))
            else:
                cases.append(
                    Case(
                        prompt=raw["prompt"],
                        context=raw.get("context", []) or [],
                        source=raw.get("source", "manual"),
                    )
                )
        return cls(id=data["id"], text=data["text"], test_cases=cases, path=path)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "text": self.text,
            "test_cases": [
                {"prompt": c.prompt, "context": c.context, "source": c.source}
                for c in self.test_cases
            ],
        }

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ValueError("no path to save to")
        target.write_text(
            yaml.safe_dump(self.to_dict(), sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        self.path = target
