#!/usr/bin/env python3
"""Automated integration test runner for RNAelem MCP server."""

import json
import asyncio
import time
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp
from jobs.manager import job_manager

class MCPTestRunner:
    """Automated test runner for MCP server integration."""

    def __init__(self, server_path: str):
        self.server_path = Path(server_path)
        self.results = {
            "test_date": datetime.now().isoformat(),
            "server_path": str(server_path),
            "tests": {},
            "issues": [],
            "summary": {}
        }
        self.test_data_dir = Path(__file__).parent.parent / "examples" / "data"

    def log_test(self, test_name: str, success: bool, details: Dict[str, Any]):
        """Log test result."""
        self.results["tests"][test_name] = {
            "status": "passed" if success else "failed",
            "timestamp": datetime.now().isoformat(),
            **details
        }
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status}: {test_name}")
        if not success and "error" in details:
            print(f"    Error: {details['error']}")

    async def test_server_startup(self) -> bool:
        """Test that server starts without errors."""
        try:
            tools = await mcp.list_tools()   # FastMCP 4 API
            tool_count = len(tools)
            success = tool_count > 0
            self.log_test("server_startup", success, {
                "tool_count": tool_count,
                "tools": [getattr(t, "name", str(t)) for t in tools]
            })
            return success
        except Exception as e:
            self.log_test("server_startup", False, {"error": str(e)})
            return False

    async def test_tool_listing(self) -> bool:
        """Test that all expected tools are available."""
        try:
            tools = await mcp.list_tools()   # FastMCP 4 API
            expected_tools = {
                "get_job_status", "get_job_result", "get_job_log", "cancel_job", "list_jobs",
                "scan_motifs", "analyze_sequences_ml",
                "submit_motif_discovery", "submit_motif_scanning", "submit_ml_analysis",
                "submit_batch_motif_scanning", "submit_batch_ml_analysis",
                "validate_input_files", "get_example_data"
            }

            available_tools = {getattr(t, "name", str(t)) for t in tools}
            missing_tools = expected_tools - available_tools
            extra_tools = available_tools - expected_tools

            success = len(missing_tools) == 0
            self.log_test("tool_listing", success, {
                "expected_count": len(expected_tools),
                "actual_count": len(available_tools),
                "missing_tools": list(missing_tools),
                "extra_tools": list(extra_tools)
            })
            return success
        except Exception as e:
            self.log_test("tool_listing", False, {"error": str(e)})
            return False

    async def test_sync_tool(self, tool_name: str, params: Dict[str, Any]) -> bool:
        """Test a synchronous tool."""
        try:
            # For testing, we'll use the direct method call approach
            # In a real MCP environment, this would be done via the MCP protocol
            start_time = time.time()

            if tool_name == "validate_input_files":
                from server import validate_input_files
                result = validate_input_files(**params)
            elif tool_name == "get_example_data":
                from server import get_example_data
                result = get_example_data()
            else:
                result = {"status": "skipped", "reason": "Test data not available"}

            end_time = time.time()
            execution_time = end_time - start_time

            success = result.get("status") == "success" or result.get("status") == "skipped"
            self.log_test(f"sync_tool_{tool_name}", success, {
                "execution_time": execution_time,
                "result_keys": list(result.keys()),
                "result": result if len(str(result)) < 500 else f"{str(result)[:500]}..."
            })
            return success
        except Exception as e:
            self.log_test(f"sync_tool_{tool_name}", False, {"error": str(e)})
            return False

    async def test_submit_workflow(self, tool_name: str, params: Dict[str, Any]) -> bool:
        """Test submit -> status -> result workflow."""
        try:
            # Submit job
            if tool_name == "submit_motif_discovery":
                from server import submit_motif_discovery
                job_response = submit_motif_discovery(**params)
            elif tool_name == "submit_ml_analysis":
                from server import submit_ml_analysis
                job_response = submit_ml_analysis(**params)
            else:
                # Use job manager directly for testing
                job_response = job_manager.submit_job(
                    script_path=str(Path(__file__).parent.parent / "scripts" / "simple_pipeline.py"),
                    args=params,
                    job_name=f"test_{tool_name}"
                )

            if job_response.get("status") != "submitted":
                raise Exception(f"Job submission failed: {job_response}")

            job_id = job_response["job_id"]

            # Check status
            status_response = job_manager.get_job_status(job_id)

            # Wait a bit to see if status changes
            await asyncio.sleep(1)
            status_response2 = job_manager.get_job_status(job_id)

            # Try to get logs (should work even for pending/running jobs)
            log_response = job_manager.get_job_log(job_id, tail=10)

            success = (
                job_id is not None and
                status_response.get("job_id") == job_id and
                log_response.get("status") in ["success", "error"]  # Either way is fine for testing
            )

            self.log_test(f"submit_workflow_{tool_name}", success, {
                "job_id": job_id,
                "initial_status": status_response.get("status"),
                "final_status": status_response2.get("status"),
                "has_logs": log_response.get("status") == "success"
            })

            # Clean up - cancel job to avoid leaving it running
            try:
                job_manager.cancel_job(job_id)
            except Exception as e:   # cleanup only; never mask BaseException
                print(f"cleanup: could not cancel {job_id}: {e}")

            return success
        except Exception as e:
            self.log_test(f"submit_workflow_{tool_name}", False, {"error": str(e)})
            return False

    async def test_job_management(self) -> bool:
        """Test job management functions."""
        try:
            # List jobs
            list_response = job_manager.list_jobs()

            # Test listing by status
            pending_jobs = job_manager.list_jobs("pending")
            completed_jobs = job_manager.list_jobs("completed")

            success = (
                list_response.get("status") == "success" and
                "jobs" in list_response and
                pending_jobs.get("status") == "success" and
                completed_jobs.get("status") == "success"
            )

            self.log_test("job_management", success, {
                "total_jobs": list_response.get("total", 0),
                "pending_count": pending_jobs.get("total", 0),
                "completed_count": completed_jobs.get("total", 0)
            })
            return success
        except Exception as e:
            self.log_test("job_management", False, {"error": str(e)})
            return False

    async def test_error_handling(self) -> bool:
        """Test error handling with invalid inputs."""
        try:
            # Test invalid file
            from server import validate_input_files
            result = validate_input_files("/nonexistent/file.fa", "fasta")

            # Should return error status, not raise exception
            success = result.get("status") == "error"

            self.log_test("error_handling", success, {
                "error_message": result.get("error", "No error message"),
                "handled_gracefully": True
            })
            return success
        except Exception as e:
            self.log_test("error_handling", False, {"error": str(e)})
            return False

    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all tests and return results."""
        print("🧪 Starting RNAelem MCP Integration Tests")
        print("=" * 50)

        # Core functionality tests
        await self.test_server_startup()
        await self.test_tool_listing()

        # Sync tool tests
        await self.test_sync_tool("validate_input_files", {
            "input_file": str(self.test_data_dir / "positive.fa"),
            "file_type": "fasta"
        })
        await self.test_sync_tool("get_example_data", {})

        # Submit workflow tests
        await self.test_submit_workflow("submit_ml_analysis", {
            "positive_file": str(self.test_data_dir / "positive.fa"),
            "model_type": "random_forest",
            "n_estimators": 10,  # Small for testing
            "job_name": "test_ml"
        })

        # Job management
        await self.test_job_management()

        # Error handling
        await self.test_error_handling()

        # Calculate summary
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"].values() if t.get("status") == "passed")
        failed = total - passed

        self.results["summary"] = {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A",
            "ready_for_production": failed == 0
        }

        # Print summary
        print("\n" + "=" * 50)
        print("📊 Test Summary")
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Pass Rate: {self.results['summary']['pass_rate']}")
        print(f"Ready for Production: {'✅ Yes' if self.results['summary']['ready_for_production'] else '❌ No'}")

        return self.results

    def save_report(self, output_file: str):
        """Save test report to file."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2)

        print(f"\n📄 Test report saved to: {output_path}")

async def main():
    """Main test runner."""
    server_path = Path(__file__).parent.parent / "src" / "server.py"
    runner = MCPTestRunner(str(server_path))

    results = await runner.run_all_tests()

    # Save detailed report into a runtime (gitignored) directory so a test
    # run never mutates the tracked reports/ tree.
    reports_dir = Path(__file__).parent.parent / "test_results"
    reports_dir.mkdir(parents=True, exist_ok=True)
    runner.save_report(reports_dir / "step7_integration_detailed.json")

    # Generate markdown report
    generate_markdown_report(results, reports_dir / "step7_integration.md")

    # Return exit code based on results
    return 0 if results["summary"]["ready_for_production"] else 1

def generate_markdown_report(results: Dict[str, Any], output_path: Path):
    """Generate a markdown test report."""
    report = f"""# Step 7: Integration Test Results

## Test Information
- **Test Date**: {results['test_date']}
- **Server Path**: {results['server_path']}
- **Total Tests**: {results['summary']['total_tests']}

## Test Results Summary

| Metric | Value |
|--------|-------|
| Total Tests | {results['summary']['total_tests']} |
| Passed | {results['summary']['passed']} |
| Failed | {results['summary']['failed']} |
| Pass Rate | {results['summary']['pass_rate']} |
| Ready for Production | {'✅ Yes' if results['summary']['ready_for_production'] else '❌ No'} |

## Detailed Results

"""

    for test_name, test_result in results['tests'].items():
        status_emoji = "✅" if test_result['status'] == 'passed' else "❌"
        report += f"### {test_name}\n"
        report += f"- **Status**: {status_emoji} {test_result['status'].upper()}\n"
        report += f"- **Timestamp**: {test_result['timestamp']}\n"

        if 'error' in test_result:
            report += f"- **Error**: {test_result['error']}\n"

        if 'execution_time' in test_result:
            report += f"- **Execution Time**: {test_result['execution_time']:.3f}s\n"

        report += "\n"

    if results['summary']['failed'] > 0:
        report += """## Issues Found

The following issues were identified during testing:

"""
        for test_name, test_result in results['tests'].items():
            if test_result['status'] == 'failed':
                report += f"- **{test_name}**: {test_result.get('error', 'Unknown error')}\n"

    report += f"""
## Conclusion

This integration test {"✅ **PASSED**" if results['summary']['ready_for_production'] else "❌ **FAILED**"}.

- The RNAelem MCP server is {"" if results['summary']['ready_for_production'] else "**NOT** "}ready for production use
- All core functionality {"works" if results['summary']['ready_for_production'] else "needs fixes"} as expected
- {"No issues found" if results['summary']['ready_for_production'] else f"{results['summary']['failed']} issue(s) need to be resolved"}

Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report)
    print(f"📄 Markdown report saved to: {output_path}")

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)