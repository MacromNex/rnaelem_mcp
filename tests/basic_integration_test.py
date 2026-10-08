#!/usr/bin/env python3
"""Basic integration test for RNAelem MCP server."""

import sys
import asyncio
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def test_basic_functionality():
    """Test basic server functionality that doesn't require MCP protocol."""
    print("🧪 RNAelem MCP Basic Integration Test")
    print("=" * 50)

    tests_passed = 0
    total_tests = 0

    # Test 1: Import server
    total_tests += 1
    try:
        from server import mcp
        print("✅ Server import successful")
        tests_passed += 1
    except Exception as e:
        print(f"❌ Server import failed: {e}")

    # Test 2: Import job manager
    total_tests += 1
    try:
        from jobs.manager import job_manager
        print(f"✅ Job manager import successful (jobs dir: {job_manager.jobs_dir})")
        tests_passed += 1
    except Exception as e:
        print(f"❌ Job manager import failed: {e}")

    # Test 3: Test job manager functionality
    total_tests += 1
    try:
        # Test listing jobs (should work even if empty)
        result = job_manager.list_jobs()
        if result.get("status") == "success":
            print(f"✅ Job manager list_jobs works (found {result.get('total', 0)} jobs)")
            tests_passed += 1
        else:
            print(f"❌ Job manager list_jobs failed: {result}")
    except Exception as e:
        print(f"❌ Job manager list_jobs failed: {e}")

    # Test 4: Check example data exists
    total_tests += 1
    try:
        examples_dir = Path(__file__).parent.parent / "examples" / "data"
        if examples_dir.exists():
            files = list(examples_dir.glob("*"))
            print(f"✅ Example data directory found with {len(files)} files")
            tests_passed += 1
        else:
            print(f"❌ Example data directory not found: {examples_dir}")
    except Exception as e:
        print(f"❌ Example data check failed: {e}")

    # Test 5: Check scripts directory
    total_tests += 1
    try:
        scripts_dir = Path(__file__).parent.parent / "scripts"
        if scripts_dir.exists():
            scripts = list(scripts_dir.glob("*.py"))
            print(f"✅ Scripts directory found with {len(scripts)} Python scripts")
            tests_passed += 1
        else:
            print(f"❌ Scripts directory not found: {scripts_dir}")
    except Exception as e:
        print(f"❌ Scripts directory check failed: {e}")

    # Test 6: Test async tool listing
    total_tests += 1
    try:
        async def test_tools():
            tools = await mcp.list_tools()   # FastMCP 4 API
            return len(tools) > 0, len(tools)

        has_tools, tool_count = asyncio.run(test_tools())
        if has_tools:
            print(f"✅ MCP tools available ({tool_count} tools)")
            tests_passed += 1
        else:
            print("❌ No MCP tools found")
    except Exception as e:
        print(f"❌ MCP tool listing failed: {e}")

    # Test 7: Test job directory creation
    total_tests += 1
    try:
        jobs_dir = Path(__file__).parent.parent / "jobs"
        if jobs_dir.exists() or job_manager.jobs_dir.exists():
            print("✅ Job directory exists or can be created")
            tests_passed += 1
        else:
            print(f"❌ Job directory issues: {jobs_dir}")
    except Exception as e:
        print(f"❌ Job directory test failed: {e}")

    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Summary")
    print(f"Passed: {tests_passed}/{total_tests}")
    print(f"Success Rate: {tests_passed/total_tests*100:.1f}%")

    if tests_passed == total_tests:
        print("✅ All basic tests passed - Server is ready for MCP testing!")
        return True
    else:
        print("❌ Some tests failed - Server needs fixes before MCP testing")
        return False

if __name__ == "__main__":
    success = test_basic_functionality()
    sys.exit(0 if success else 1)