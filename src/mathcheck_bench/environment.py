"""Describe the environment a scorecard was produced in, so results can be reproduced."""

from __future__ import annotations

import hashlib
import platform
import sys
from importlib import metadata, resources
from pathlib import Path
from typing import Dict, Optional, Union

TRACKED_PACKAGES = ("math-verify", "sympy", "lark", "antlr4-python3-runtime", "latex2sympy2_extended")


def suite_sha256(path: Optional[Union[str, Path]] = None) -> str:
    if path is None:
        data = resources.files("mathcheck_bench").joinpath("data/cases.jsonl").read_bytes()
    else:
        data = Path(path).read_bytes()
    return hashlib.sha256(data).hexdigest()


def environment_report(cases_path: Optional[Union[str, Path]] = None, n_cases: int = 0,
                       timeout: Optional[float] = None) -> Dict[str, object]:
    from . import __version__

    versions = {}
    for pkg in TRACKED_PACKAGES:
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = None
    return {
        "mathcheck_bench": __version__,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "suite": str(cases_path) if cases_path else "bundled",
        "suite_sha256": suite_sha256(cases_path),
        "cases": n_cases,
        "timeout_seconds": timeout,
        "packages": versions,
        "note": "Checkers are deterministic; no random seed is involved in scoring.",
    }
