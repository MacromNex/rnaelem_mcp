"""BUG-J: analyze_sequences_ml must return serializable structured content."""
import asyncio
from pathlib import Path

from fastmcp import Client

ROOT = Path(__file__).resolve().parent.parent
POS = str(ROOT / "examples" / "data" / "positive.fa")


def test_analyze_sequences_ml_over_transport(stub_tools, tmp_path):
    from server import mcp

    async def go():
        async with Client(mcp) as c:
            return await c.call_tool("analyze_sequences_ml", {
                "positive_file": POS, "model_type": "random_forest",
                "n_estimators": 20, "output_dir": str(tmp_path / "ml"),
            })

    result = asyncio.get_event_loop().run_until_complete(go())
    assert result is not None
