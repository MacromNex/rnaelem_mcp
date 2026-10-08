"""Shared pytest fixtures for RNAelem MCP tests.

Provides fast stub replacements for the external RNAelem CLI tools so that
job/CLI contract tests can run without the real C++ toolkit.
"""
import os
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

STUB_ELEM = """#!/usr/bin/env python3
import sys, os
from pathlib import Path
args = sys.argv[1:]
if not args:
    sys.exit(2)
sub = args[0]
def opt(name, default=None):
    return args[args.index(name)+1] if name in args else default
if sub == "pipeline":
    out = Path(opt("-o", "elem_out"))
    (out / "model-1").mkdir(parents=True, exist_ok=True)
    (out / "model-1" / "train.model").write_text("stub model\\n")
    (out / "model-1" / "train.raw").write_text("stub raw\\n")
    print("stub pipeline done")
elif sub == "scan":
    out = Path(opt("-o", "scan_out"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "scan.raw").write_text(
        "id: @1\\nexist prob: 0.9\\nmotif region: 1 - 9\\nseq: ACGUACGUACGU\\nmot: (.....)\\n")
    print("stub scan done")
else:
    sys.exit(2)
"""

STUB_DISHUFFLE = """#!/usr/bin/env python3
import sys
from pathlib import Path
# Emit a dinucleotide-shuffled copy of the input FASTA (deterministic reversal).
paths = [a for a in sys.argv[1:] if not a.startswith("-")]
seqs = []
name, buf = None, []
for p in paths:
    try:
        txt = Path(p).read_text()
    except Exception:
        continue
    for line in txt.splitlines():
        if line.startswith(">"):
            if name is not None:
                seqs.append((name, "".join(buf)))
            name, buf = line[1:].strip() or "seq", []
        else:
            buf.append(line.strip())
    if name is not None:
        seqs.append((name, "".join(buf)))
    name, buf = None, []
for nm, sq in seqs:
    sys.stdout.write(f">{nm}_shuf\\n{sq[::-1]}\\n")
"""

STUB_KMER = """#!/usr/bin/env python3
import sys
from pathlib import Path
seqs = []
paths = [a for a in sys.argv[1:] if not a.startswith("-")]
for p in paths:
    try:
        txt = Path(p).read_text()
    except Exception:
        continue
    name = None
    buf = []
    for line in txt.splitlines():
        if line.startswith(">"):
            if name is not None:
                seqs.append((name, "".join(buf)))
            name, buf = line[1:].strip() or "seq", []
        else:
            buf.append(line.strip())
    if name is not None:
        seqs.append((name, "".join(buf)))
for i, (name, seq) in enumerate(seqs):
    sys.stdout.write(f"@{name}\\n{seq}\\n+\\n{'I'*len(seq)}\\n")
"""


@pytest.fixture
def stub_tools(tmp_path, monkeypatch):
    """Prepend a stub bin/ (elem, kmer-psp.py) to PATH for offline tests."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    for name, content in (("elem", STUB_ELEM), ("kmer-psp.py", STUB_KMER), ("dishuffle.py", STUB_DISHUFFLE)):
        f = bindir / name
        f.write_text(content)
        f.chmod(f.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    return bindir
