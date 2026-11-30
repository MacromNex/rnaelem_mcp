# RNAelem MCP

**RNA sequence-structure motif discovery and scanning via Docker**

An MCP (Model Context Protocol) server for RNAelem, a C++ toolkit that discovers RNA motifs combining sequence and local secondary structure. The image includes the compiled RNAelem binaries and the tools needed to render motif figures:
- Discover sequence-structure motifs from a set of positive sequences (RNAelem pipeline)
- Scan new RNA sequences with a trained RNAelem model and report per-sequence motif probabilities
- Machine-learning analysis of sequences using RNAelem features (Random Forest, Gradient Boosting)
- Validate FASTA, pattern, and model input files
- Background job submission and tracking for long-running discovery

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/rnaelem_mcp:latest
claude mcp add rnaelem -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/rnaelem_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/rnaelem_mcp.git
cd rnaelem_mcp
docker build -t rnaelem_mcp:latest .
claude mcp add rnaelem -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` rnaelem_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
The image includes the compiled RNAelem binaries (`elem`, `RNAelem`, `RNAelem-logo`, `RNAelem-plot`) plus rsvg-convert and ImageMagick/Ghostscript for motif figures.

**Requirements:**
- Docker
- Claude Code installed

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'rnaelem' in the output
```

In Claude Code, you can now use all 14 RNAelem tools:
- `scan_motifs` — Scan RNA sequences for motifs using a trained RNAelem model
- `analyze_sequences_ml` — Machine-learning analysis of RNA sequences using RNAelem features
- `validate_input_files` — Validate input file format and content (FASTA, pattern, or model)
- `get_example_data` — List available example datasets for testing
- `submit_motif_discovery` — Submit the RNAelem motif discovery pipeline as a background job
- `submit_motif_scanning` — Submit large-scale motif scanning as a background job
- `submit_ml_analysis` — Submit large-scale machine-learning analysis as a background job
- `submit_batch_motif_scanning` — Submit batch motif scanning for multiple input files
- `submit_batch_ml_analysis` — Submit batch ML analysis for multiple datasets
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts for motif discovery, scanning, and ML analysis
  - Full tool reference and example prompts
  - Demo data and configuration files
  - Performance notes and development

---

## Usage Examples

Once registered, you can use the RNAelem tools directly in Claude Code. Here are some common workflows (`scan_motifs` needs a trained model; see [Troubleshooting](#troubleshooting) for how to train one):

### Example 1: Motif Scanning

```
I have RNA sequences in /path/to/sequences.fa and a trained RNAelem model at /path/to/elem_out/model-1/train.model. Use scan_motifs with threshold 0.5 and save JSON results to /path/to/results/scan.json. How many sequences contain the motif, and what are the highest probabilities?
```

### Example 2: Compare Thresholds

```
Run scan_motifs on /path/to/sequences.fa with the model /path/to/elem_out/model-1/train.model at thresholds 0.3 and 0.7, saving CSV output to /path/to/results/. Summarize how the number of motif-positive sequences changes.
```

### Example 3: Validate Inputs

```
Use validate_input_files to check /path/to/positive.fa as a fasta file and /path/to/patterns.txt as a pattern file, and report the sequence count and whether the pattern is valid before I start motif discovery.
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**No trained model to scan with?**
- No usable model ships with the MCP, and `submit_motif_discovery` is currently broken (see below). Train one with the RNAelem binary in the same image; the model is written to `elem_out/model-1/train.model` in the working directory:
```bash
docker run --rm --user `id -u`:`id -g` -v `pwd`:`pwd` -w `pwd` ghcr.io/macromnex/rnaelem_mcp:latest elem pipeline -p positive.fa -m patterns.txt
```

**`submit_*` jobs exit with code 2?**
- Known limitation: all `submit_*` tools pass command-line flags the scripts do not accept, so every background job fails with an argparse error. Use the synchronous tools instead.

**`analyze_sequences_ml` fails with "Unable to serialize unknown type: RandomForestClassifier"?**
- Known limitation: the analysis runs and writes `metrics.json` to `output_dir` (which is required), but the tool response itself cannot be returned. Read the metrics file from `output_dir` instead.

---

## License

Based on [RNAelem](https://github.com/iyak/RNAelem) — MIT
