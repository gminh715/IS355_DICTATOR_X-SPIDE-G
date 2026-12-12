"""Check local Markdown links and LaTeX dependencies without network access."""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def check_documentation() -> list[str]:
    errors: list[str] = []
    markdown = [
        ROOT / "README.md",
        *sorted((ROOT / "doc").rglob("*.md")),
        *sorted((ROOT / "final_report").rglob("*.md")),
    ]
    for path in markdown:
        text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for match in re.finditer(r"\]\(<?([^\s)>]+)>?(?:\s+\"[^\"]*\")?\)", text):
            target = urlsplit(match[1])
            if target.scheme or target.netloc or not target.path:
                continue
            destination = (path.parent / unquote(target.path)).resolve()
            if not destination.exists():
                line = text[:match.start()].count("\n") + 1
                errors.append(f"{path.relative_to(ROOT)}:{line}: missing {match[1]}")
    tex_files = [
        *sorted((ROOT / "doc").rglob("*.tex")),
        *sorted((ROOT / "final_report").rglob("*.tex")),
    ]
    for path in tex_files:
        text = re.sub(r"(?<!\\)%[^\n]*", "", path.read_text(encoding="utf-8"))
        for match in re.finditer(r"\\(includegraphics|input|include|bibliography)(?:\[[^\]]*\])?\{([^}]+)\}", text):
            command, targets = match.groups()
            for target in targets.split(","):
                destination = path.parent / target.strip()
                extensions = {"includegraphics": (".pdf", ".png", ".jpg"), "bibliography": (".bib",)}.get(command, (".tex",))
                if not destination.is_file() and not any(destination.with_suffix(ext).is_file() for ext in extensions):
                    errors.append(f"{path.relative_to(ROOT)}: missing LaTeX asset {target}")
    return errors


def main() -> None:
    errors = check_documentation()
    if errors:
        raise SystemExit("\n".join(errors))
    print("PASS: local documentation links and LaTeX assets exist.")


if __name__ == "__main__":
    main()
