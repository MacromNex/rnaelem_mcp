# Step 7: Integration Test Prompts

## Tool Discovery Tests

### Prompt 1: List All Tools
"What tools are available from RNAelem? Give me a brief description of each."

### Prompt 2: Tool Details
"Explain how to use the scan_motifs tool, including all parameters."

## Synchronous Tool Tests

### Prompt 3: Basic Execution - Motif Scanning
"Use scan_motifs with input_file='examples/data/positive.fa', model_file='results/test.model', and threshold=0.7"

### Prompt 4: Basic Execution - ML Analysis
"Run analyze_sequences_ml on examples/data/positive.fa with model_type='random_forest' and n_estimators=50"

### Prompt 5: Validation Tool
"Validate the input file 'examples/data/positive.fa' as a FASTA file using validate_input_files"

### Prompt 6: Get Example Data
"Show me what example datasets are available for testing with get_example_data"

### Prompt 7: Error Handling - Invalid File
"Try running scan_motifs with input_file='/fake/path.fa', model_file='test.model'"

## Submit API Tests (Long-Running Jobs)

### Prompt 8: Submit Long Task - Motif Discovery
"Submit a motif discovery job for examples/data/positive.fa with pattern file examples/data/simple_pattern.txt"

### Prompt 9: Check Job Status
"Check the status of job {job_id}" (replace {job_id} with actual job ID from previous test)

### Prompt 10: Submit Long Task - Large ML Analysis
"Submit a large ML analysis job for examples/data/positive.fa with model_type='gradient_boost' and n_estimators=500"

### Prompt 11: List All Jobs
"List all submitted jobs"

### Prompt 12: List Jobs by Status
"List all jobs with status 'completed'"

### Prompt 13: View Job Logs
"Show me the last 30 lines of logs for job {job_id}"

### Prompt 14: Get Job Results
"Get the results for completed job {job_id}"

### Prompt 15: Cancel Running Job
"Cancel job {job_id}"

## Batch Processing Tests

### Prompt 16: Batch Submit - Multiple Files
"Process multiple files in batch using submit_batch_motif_scanning with input_files=['examples/data/positive.fa'], model_file='test.model', threshold=0.6"

### Prompt 17: Batch ML Analysis
"Submit batch ML analysis for multiple datasets: positive_files=['examples/data/positive.fa']"

### Prompt 18: Batch Results
"Get all results from the batch processing job {batch_job_id}"

## End-to-End Scenarios

### Prompt 19: Full Workflow - Discovery to Scanning
"I have RNA sequences in examples/data/positive.fa. First, discover motifs using examples/data/simple_pattern.txt as the pattern, then scan the sequences using the trained model."

### Prompt 20: ML Analysis Pipeline
"Analyze the sequences in examples/data/positive.fa using machine learning:
1. First validate the input file
2. Then run ML analysis with random forest
3. Finally submit a large-scale analysis with gradient boosting for comparison"

### Prompt 21: Iterative Analysis
"Load and validate examples/data/positive.fa, then if valid, run both motif discovery and ML analysis in parallel as background jobs"

### Prompt 22: Error Recovery
"Submit a motif discovery job with an invalid pattern file. If it fails, show me the error log and suggest what might be wrong."

### Prompt 23: Job Management Workflow
"Submit 3 different analysis jobs, then show me their statuses, cancel one that's running, and get results from any completed ones"

### Prompt 24: Conditional Processing
"If the file examples/data/positive.fa has more than 10 sequences, submit it for batch processing. Otherwise, analyze it directly."

## Performance & Load Tests

### Prompt 25: Multiple Sync Operations
"Run these operations in parallel: validate examples/data/positive.fa, get example data info, and scan motifs with a mock model"

### Prompt 26: Job Queue Management
"Submit 5 background jobs and monitor their progress until all complete"

### Prompt 27: Resource Usage
"Submit a large analysis job, then while it's running, submit 2 more jobs and show me the queue status"

## Error Handling & Edge Cases

### Prompt 28: Invalid Parameters
"Try to run analyze_sequences_ml with test_size=2.0 (invalid range)"

### Prompt 29: Missing Files
"Attempt to scan motifs with a non-existent input file and non-existent model"

### Prompt 30: Malformed Job ID
"Try to get status for job 'invalid-job-id-123'"

### Prompt 31: Cancel Non-Existent Job
"Try to cancel job 'fake-job-456'"

### Prompt 32: Empty Input Files
"Try to validate an empty file or analyze an empty sequence file"

## Integration Verification

### Prompt 33: Tool Count Verification
"How many tools does RNAelem provide? List them all."

### Prompt 34: Job Manager Health Check
"List all jobs ever submitted and show me the job directory structure"

### Prompt 35: Cross-Tool Workflow
"Use multiple RNAelem tools in sequence: validate input → analyze with ML → submit discovery job → get all results"

## Expected Response Patterns

For sync tools, expect:
```json
{
  "status": "success",
  "result": { ... },
  "metadata": { ... }
}
```

For submit API, expect initial response:
```json
{
  "status": "submitted",
  "job_id": "abc12345",
  "message": "Job submitted. Use get_job_status('abc12345') to check progress."
}
```

For job status, expect:
```json
{
  "job_id": "abc12345",
  "status": "running|completed|failed|pending|cancelled",
  "submitted_at": "2024-01-01T12:00:00",
  "started_at": "2024-01-01T12:01:00",
  "completed_at": "2024-01-01T12:10:00"
}
```

For errors, expect:
```json
{
  "status": "error",
  "error": "Clear error message"
}
```

## Success Criteria

- [ ] All 14 tools discoverable
- [ ] Sync tools respond within 30 seconds
- [ ] Submit API returns job IDs
- [ ] Job status updates correctly (pending → running → completed)
- [ ] Job results retrievable after completion
- [ ] Job logs contain meaningful information
- [ ] Batch processing handles multiple inputs
- [ ] Error messages are clear and helpful
- [ ] Job cancellation works for running jobs
- [ ] No memory leaks or zombie processes