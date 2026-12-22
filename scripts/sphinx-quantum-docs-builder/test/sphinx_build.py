import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Build:
    out: Path
    warnings: str

    def mdx(self, docname: str = "index") -> str:
        return (self.out / f"{docname}.mdx").read_text(encoding="utf-8")

    def manifest(self) -> dict:
        return json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))

    def files(self) -> list[str]:
        return sorted(
            path.relative_to(self.out).as_posix()
            for path in self.out.rglob("*")
            if path.is_file()
        )


BuildProject = Callable[..., Build]
