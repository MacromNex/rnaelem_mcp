#!/bin/bash
# Quick setup script for RNAelem MCP
# RNA motif discovery, analysis, and machine learning

set -e
cd "$(dirname "$0")"

echo "Setting up RNAelem MCP..."

# Create the conda/mamba environment only if it is missing.
# NOTE: re-running `mamba create -p ./env` on an existing prefix makes the
# conda solver sync the prefix to the requested spec and *removes* every
# pip-installed package, so guard it.
if [ ! -d ./env ]; then
  (command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.10 -y) || \
  (command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.10 -y) || \
  (echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)
else
  echo "Environment ./env already exists - skipping creation (keeps pip packages)"
fi

# Install Python dependencies (pytest is needed to run tests/)
./env/bin/pip install numpy scipy pandas scikit-learn loguru click tqdm pytest

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp loguru

echo "Setup complete for RNAelem MCP!"
echo "To activate: conda activate ./env"
