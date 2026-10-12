"""Every documented config key must exist and actually be honoured.

Regression for the case where configs/*.json advertised keys
(include_metadata / include_intermediate_files / cv_folds) that no code ever
read, and output_format advertised "raw" which save_results() rejects.
"""
import ast
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAIRS = [
    ("simple_pipeline_config.json", "simple_pipeline.py"),
    ("motif_scanning_config.json", "motif_scanning.py"),
    ("ml_analysis_config.json", "ml_analysis.py"),
]


def _default_config_keys(script: str):
    tree = ast.parse((ROOT / "scripts" / script).read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == "DEFAULT_CONFIG" for t in node.targets):
            return {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    raise AssertionError(f"DEFAULT_CONFIG not found in {script}")


@pytest.mark.parametrize("cfg,script", PAIRS)
def test_config_keys_exist_in_defaults(cfg, script):
    keys = {k for k in json.loads((ROOT / "configs" / cfg).read_text())
            if not k.startswith("_")}
    assert keys <= _default_config_keys(script), (cfg, keys - _default_config_keys(script))


@pytest.mark.parametrize("cfg,script", PAIRS)
def test_default_config_keys_are_actually_read(cfg, script):
    """A DEFAULT_CONFIG key that is never read is a dead, misleading option."""
    src = (ROOT / "scripts" / script).read_text()
    body = src.replace("DEFAULT_CONFIG = {", "DEFAULT_CONFIG_LITERAL = {", 1)
    dead = []
    for key in _default_config_keys(script):
        patterns = [
            rf"(?:config|DEFAULT_CONFIG)\.get\(\s*['\"]{key}['\"]",
            rf"(?:config|DEFAULT_CONFIG)\[\s*['\"]{key}['\"]\s*\]",
        ]
        # ignore the DEFAULT_CONFIG literal itself
        body_wo_literal = re.sub(r"DEFAULT_CONFIG_LITERAL = \{.*?\n\}", "", body, flags=re.S)
        if not any(re.search(p, body_wo_literal) for p in patterns):
            dead.append(key)
    assert not dead, f"{script}: DEFAULT_CONFIG keys never read: {dead}"


def test_motif_scanning_config_output_format_matches_cli():
    opts = json.loads((ROOT / "configs" / "motif_scanning_config.json").read_text())["_options"]["output_format"]
    src = (ROOT / "scripts" / "motif_scanning.py").read_text()
    choices = set(re.search(r"choices=\[([^\]]*)\]", src).group(1).replace("'", "").replace('"', "").split(", "))
    assert set(opts) == choices, (opts, choices)
