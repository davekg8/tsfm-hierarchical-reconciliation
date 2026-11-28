import json

import numpy as np
import yaml

from tsfm_hier.provenance import environment, set_seed, write_provenance


def test_set_seed_makes_numpy_reproducible():
    set_seed(7)
    a = np.random.rand(3)
    set_seed(7)
    assert np.array_equal(a, np.random.rand(3))


def test_write_provenance(tmp_path):
    cfg = {"dataset": "TourismLarge", "seed": 42, "models": ["ets"]}
    write_provenance(tmp_path, cfg)
    env = json.loads((tmp_path / "environment.json").read_text(encoding="utf-8"))
    assert env["seed"] == 42
    assert "numpy" in env["packages"]
    assert env["device"] in ("cpu", "cuda")
    assert yaml.safe_load((tmp_path / "config.yaml").read_text(encoding="utf-8")) == cfg


def test_environment_has_git_commit():
    assert environment()["git_commit"]
