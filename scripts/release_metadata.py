"""Resolve the submission tag and source commit used by paper and slide builds."""
from __future__ import annotations

from pathlib import Path
import re
import subprocess


def release_identity(root: Path, revision: str | None = None) -> tuple[str, str]:
    manuscript = (root / "final_report/paper/main.tex").read_text(encoding="utf-8")
    match = re.search(r"\\newcommand\{\\repotag\}\{([^}]+)\}", manuscript)
    if match is None:
        raise ValueError("The manuscript must declare its submission tag with \\repotag")
    tag = match.group(1)
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", (revision or "HEAD") + "^{commit}"],
        cwd=root, text=True,
    ).strip()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if commit != head:
        raise ValueError("Check out the requested source commit before building its submission")
    tag_ref = "refs/tags/" + tag
    exists = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", tag_ref], cwd=root, capture_output=True,
    )
    if exists.returncode == 0:
        tagged_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", tag_ref + "^{commit}"], cwd=root, text=True,
        ).strip()
        if tagged_commit != commit:
            raise ValueError(f"Submission tag {tag} identifies another commit; check out {tag} to rebuild it")
        clean = subprocess.run(["git", "diff", "--quiet", commit, "--"], cwd=root, capture_output=True)
        if clean.returncode == 1:
            raise ValueError(f"Tracked sources differ from {tag}; build the unchanged submission checkout")
        if clean.returncode != 0:
            raise RuntimeError("Could not check tracked submission sources")
    elif exists.returncode != 1:
        raise RuntimeError(f"Could not check submission tag {tag}")
    return tag, commit
