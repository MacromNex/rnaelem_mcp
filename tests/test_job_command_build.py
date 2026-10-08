"""BUG-B: job commands must handle boolean flags and lists correctly."""
from jobs.manager import build_script_command


def test_bool_true_becomes_bare_flag_false_omitted():
    cmd = build_script_command("/x/s.py", {"verbose": True, "force": False})
    assert "--verbose" in cmd
    assert "--force" not in cmd
    assert "True" not in cmd and "False" not in cmd


def test_list_expands_under_single_option():
    cmd = build_script_command("/x/s.py", {"input": ["a.fa", "b.fa"]})
    i = cmd.index("--input")
    assert cmd[i + 1:i + 3] == ["a.fa", "b.fa"]


def test_scalar_pairs_and_interpreter():
    cmd = build_script_command("/x/s.py", {"threshold": 0.7})
    assert cmd[cmd.index("--threshold") + 1] == "0.7"
    assert cmd[1] == "/x/s.py"
    assert "python" in cmd[0]
