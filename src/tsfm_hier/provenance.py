"""Provenance of a run: seed and software / model versions, so that a result can be tied to
the exact environment that produced it.

`set_seed` fixes the generators of `random`, NumPy and (if installed) PyTorch. None of the
forecasters of this project samples (the foundation models return quantiles), so the seed
does not change any current number; it protects future models that would sample.

`environment` records what changes the numbers when it changes: package versions, the git
commit of this repository, the device (CPU or GPU name) and, for each foundation model found
in the local Hugging Face cache, the snapshot (commit hash of the weights) that was loaded.
`write_provenance` writes it to ``environment.json`` next to the results, with a copy of the
config (``config.yaml``).
"""

from __future__ import annotations

import json
import platform
import random
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np
import yaml

PACKAGES = (
    "numpy", "pandas", "scipy", "statsforecast", "hierarchicalforecast", "datasetsforecast",
    "torch", "chronos-forecasting", "timesfm", "uni2ts", "gluonts", "transformers",
    "huggingface-hub",
)

HF_MODELS = (
    "amazon/chronos-2", "amazon/chronos-bolt-small", "amazon/chronos-bolt-base",
    "google/timesfm-2.5-200m-pytorch", "google/timesfm-3.0-pytorch",
    "Salesforce/moirai-2.0-R-small",
)


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
    except ImportError:
        return
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _version(pkg: str) -> str | None:
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return None


def _git_commit() -> str | None:
    try:
        root = Path(__file__).resolve().parents[2]
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        dirty = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
            capture_output=True, text=True, timeout=10, check=True,
        ).stdout.strip()
        return out.stdout.strip() + ("+modifications" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return None


def _device() -> dict:
    try:
        import torch
    except ImportError:
        return {"device": "cpu"}
    if torch.cuda.is_available():
        return {"device": "cuda", "gpu": torch.cuda.get_device_name(0),
                "cuda": torch.version.cuda}
    return {"device": "cpu"}


def _hf_snapshots() -> dict:
    """Commit hash of each known model present in the local Hugging Face cache (no network)."""
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:
        return {}
    found = {}
    for repo in HF_MODELS:
        for fname in ("config.json", "model.safetensors"):
            path = try_to_load_from_cache(repo, fname)
            if isinstance(path, str):
                found[repo] = Path(path).parent.name  # .../snapshots/<commit>/<file>
                break
    return found


def environment() -> dict:
    return {
        "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _git_commit(),
        **_device(),
        "packages": {p: v for p in PACKAGES if (v := _version(p))},
        "hf_model_snapshots": _hf_snapshots(),
    }


def write_provenance(out: Path, cfg: dict) -> dict:
    """Write environment.json and config.yaml in `out`; return the environment."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    env = {"seed": cfg.get("seed"), **environment()}
    (out / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    (out / "config.yaml").write_text(
        yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    return env
