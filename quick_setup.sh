#!/bin/bash
# Quick setup script for RNAelem MCP
# RNA motif discovery, analysis, and machine learning

set -e
cd "$(dirname "$0")"

echo "Setting up RNAelem MCP..."

# Create conda/mamba environment with Python 3.10
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.10 -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.10 -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install Python dependencies
./env/bin/pip install numpy scipy pandas scikit-learn loguru click tqdm

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp loguru

echo "Setup complete for RNAelem MCP!"
echo "To activate: conda activate ./env"
