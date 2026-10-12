#!/usr/bin/env python3
"""
Script: ml_analysis.py
Description: Machine learning analysis of RNA sequences using RNAelem features

Original Use Case: examples/use_case_5_ml_analysis.py
Dependencies Removed: Optional ML libraries (catboost, lightgbm) - falls back to sklearn

Usage:
    python scripts/ml_analysis.py --positive <fasta_file> --output <output_dir>

Example:
    python scripts/ml_analysis.py --positive examples/data/positive.fa --output results/ml_analysis
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Union, Optional, Dict, Any, List

from lib.utils import cli_overrides
from lib.features import build_dataset, read_fasta_sequences, write_normalized_fasta

# Essential ML packages
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer

# Optional ML libraries - graceful degradation
try:
    from sklearn.ensemble import GradientBoostingClassifier
    GRADIENT_BOOST_AVAILABLE = True
except ImportError:
    GRADIENT_BOOST_AVAILABLE = False

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "model_type": "random_forest",  # random_forest, gradient_boost
    "test_size": 0.3,
    "random_state": 42,
    "n_estimators": 100,
    "max_depth": 10,
    "feature_importance_top_n": 20,
    "verbose": False
}

# ==============================================================================
# Utility Functions (inlined and simplified from original)
# ==============================================================================
def run_command(cmd: List[str], description: str = "") -> Optional[subprocess.CompletedProcess]:
    """Run a command and handle errors."""
    if DEFAULT_CONFIG.get("verbose", False):
        print(f"Running: {description}")
        print(f"Command: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return result
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")
        if e.stderr:
            print("Stderr:", e.stderr[:300] + "..." if len(e.stderr) > 300 else e.stderr)
        return None

def generate_negative_sequences(positive_file: Path, output_file: Path) -> bool:
    """Generate negative sequences using dishuffle.

    dishuffle.py only understands uppercase A/C/G/U, so the input is
    normalised (upper-case, T -> U) into a temporary FASTA first.
    """
    tmp_fasta = None
    try:
        sequences = read_fasta_sequences(positive_file)
        with tempfile.NamedTemporaryFile("w", suffix=".fa", delete=False) as tmp:
            tmp_fasta = Path(tmp.name)
        write_normalized_fasta(tmp_fasta, sequences)

        result = run_command(["dishuffle.py", str(tmp_fasta)],
                             "Generating negative sequences")
        if result is None:
            return False

        with open(output_file, 'w') as f:
            f.write(result.stdout)
        return True
    except Exception as e:
        print(f"Error generating negative sequences: {e}")
        return False
    finally:
        if tmp_fasta is not None:
            try:
                os.remove(tmp_fasta)
            except OSError:
                pass

def create_combined_dataset(positive_file: Path, negative_file: Path, output_file: Path) -> bool:
    """Combine positive and negative sequences into one file."""
    try:
        with open(output_file, 'w') as out_f:
            # Copy positive sequences
            with open(positive_file, 'r') as pos_f:
                out_f.write(pos_f.read())

            # Copy negative sequences
            with open(negative_file, 'r') as neg_f:
                out_f.write(neg_f.read())

        return True
    except Exception as e:
        print(f"Error creating combined dataset: {e}")
        return False

def train_model(X: np.ndarray, y: np.ndarray, config: Dict[str, Any]) -> Any:
    """Train a machine learning model."""
    model_type = config.get("model_type", "random_forest")

    if model_type == "random_forest":
        model = RandomForestClassifier(
            n_estimators=config.get("n_estimators", 100),
            max_depth=config.get("max_depth", 10),
            random_state=config.get("random_state", 42)
        )
    elif model_type == "gradient_boost" and GRADIENT_BOOST_AVAILABLE:
        model = GradientBoostingClassifier(
            n_estimators=config.get("n_estimators", 100),
            max_depth=config.get("max_depth", 10),
            random_state=config.get("random_state", 42)
        )
    else:
        print(f"Model type {model_type} not available, using RandomForest")
        model = RandomForestClassifier(
            n_estimators=config.get("n_estimators", 100),
            max_depth=config.get("max_depth", 10),
            random_state=config.get("random_state", 42)
        )

    model.fit(X, y)
    return model

# ==============================================================================
# Core Function (main logic extracted and simplified from use case)
# ==============================================================================
def run_ml_analysis(
    positive_file: Union[str, Path],
    output_dir: Union[str, Path],
    negative_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Perform machine learning analysis of RNA sequences using RNAelem features.

    Args:
        positive_file: Path to FASTA file with positive sequences
        output_dir: Path to output directory
        negative_file: Path to negative sequences (optional, will generate if not provided)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - model: Trained model object
            - metrics: Performance metrics
            - feature_importance: Feature importance scores
            - output_dir: Path to output directory
            - metadata: Execution metadata

    Example:
        >>> result = run_ml_analysis("positive.fa", "output/")
        >>> print(f"AUC: {result['metrics']['auc']:.3f}")
    """
    # Setup
    positive_file = Path(positive_file)
    output_dir = Path(output_dir)
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    # run_command() reads the module-global DEFAULT_CONFIG for tracing;
    # mirror the resolved config so --verbose/-v actually takes effect.
    for _k in DEFAULT_CONFIG:
        if _k in config:
            DEFAULT_CONFIG[_k] = config[_k]

    # Validation
    model_type = config.get("model_type", "random_forest")
    if model_type not in ("random_forest", "gradient_boost"):
        raise ValueError(
            f"Unsupported model_type: {model_type!r} "
            "(expected 'random_forest' or 'gradient_boost')")

    if not positive_file.exists():
        raise FileNotFoundError(f"Positive file not found: {positive_file}")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate negative sequences if not provided
    if negative_file is None:
        negative_file = output_dir / "negative_sequences.fa"
        if not generate_negative_sequences(positive_file, negative_file):
            raise RuntimeError("Failed to generate negative sequences")
    else:
        negative_file = Path(negative_file)
        if not negative_file.exists():
            raise FileNotFoundError(f"Negative file not found: {negative_file}")

    # Keep an inspectable combined file (positives followed by negatives)
    combined_file = output_dir / "combined_sequences.fa"
    if not create_combined_dataset(positive_file, negative_file, combined_file):
        raise RuntimeError("Failed to create combined dataset")

    # Build a labelled k-mer dataset from the sequences themselves. kmer-psp.py
    # is deliberately NOT used here: with one input it emits constant scores,
    # and with two inputs it emits only the positive set, so it cannot supply
    # both classes. Features are k-mer frequencies (k=1..3), labels come from
    # the source file (positives=1, negatives=0).
    X, y, feature_names = build_dataset(positive_file, negative_file)
    if len(np.unique(y)) < 2:
        raise ValueError("ML analysis needs both positive and negative sequences")

    # Persist the feature matrix for inspection
    with open(output_dir / "features.csv", "w") as f:
        f.write("label," + ",".join(feature_names) + "\n")
        for label, row in zip(y, X):
            f.write(str(int(label)) + "," + ",".join(f"{v:.6f}" for v in row) + "\n")

    # Handle missing values
    imputer = SimpleImputer(strategy='median')
    X = imputer.fit_transform(X)

    # Split data (stratified so both classes are represented in the split)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.get("test_size", 0.3),
        random_state=config.get("random_state", 42), stratify=y
    )

    # Train model
    model = train_model(X_train, y_train, config)
    if len(getattr(model, "classes_", [])) < 2:
        raise ValueError("Training data collapsed to a single class")

    # Evaluate model
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1] if hasattr(model, 'predict_proba') else y_pred

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "auc": roc_auc_score(y_test, y_pred_proba) if len(np.unique(y_test)) > 1 else 0.0,
    }

    # Feature importance
    feature_importance = []
    if hasattr(model, 'feature_importances_'):
        importance_indices = np.argsort(model.feature_importances_)[::-1]
        top_n = config.get("feature_importance_top_n", 20)
        feature_importance = [
            {
                "feature_index": int(idx),
                "feature": feature_names[idx] if idx < len(feature_names) else str(idx),
                "importance": float(model.feature_importances_[idx])
            }
            for idx in importance_indices[:top_n]
        ]

    # Save results
    results = {
        # str(model) keeps the payload JSON-serializable for MCP transport; the
        # fitted estimator object itself cannot cross the MCP boundary.
        "model": str(model),
        "metrics": metrics,
        "feature_importance": feature_importance,
        "output_dir": str(output_dir),
        "metadata": {
            "positive_file": str(positive_file),
            "negative_file": str(negative_file),
            "config": config,
            "n_features": X.shape[1],
            "n_samples": X.shape[0],
            "n_positive": int(np.sum(y)),
            "n_negative": int(len(y) - np.sum(y))
        }
    }

    # Save metrics to file
    with open(output_dir / "metrics.json", 'w') as f:
        metrics_to_save = {
            "metrics": metrics,
            "feature_importance": feature_importance,
            "metadata": results["metadata"]
        }
        json.dump(metrics_to_save, f, indent=2)

    return results

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--positive', '-p', required=True, nargs='+',
                       help='One or more input FASTA files with positive sequences')
    parser.add_argument('--negative', '-n', nargs='+',
                       help='Input FASTA file(s) with negative sequences (optional)')
    parser.add_argument('--output', '-o', required=True,
                       help='Output directory')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--model-type', '-t', choices=['random_forest', 'gradient_boost'],
                       default=None, help='Type of ML model to use')
    parser.add_argument('--test-size', type=float, default=None,
                       help='Train/test split ratio (default: 0.3)')
    parser.add_argument('--n-estimators', type=int, default=None,
                       help='Number of trees in the ensemble (default: 100)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')

    args = parser.parse_args()

    # Run
    try:
        # Load config if provided
        config = {}
        if args.config:
            with open(args.config) as f:
                config = json.load(f)

        # Apply only the CLI options the user actually set (--config wins otherwise).
        config.update(cli_overrides(model_type=args.model_type,
                                    test_size=args.test_size,
                                    n_estimators=args.n_estimators,
                                    verbose=args.verbose))

        positives = args.positive
        negatives = args.negative or []

        # Batch mode: several positive datasets.
        if len(positives) > 1:
            outroot = Path(args.output)
            results = []
            used_names = set()
            for i, pos in enumerate(positives):
                if len(negatives) == len(positives):
                    neg = negatives[i]
                elif len(negatives) == 1:
                    neg = negatives[0]
                else:
                    neg = None
                # Same-named inputs from different directories must not share
                # (and overwrite) one output directory.
                stem = Path(pos).stem
                name = stem
                suffix = 2
                while name in used_names:
                    name = f"{stem}-{suffix}"
                    suffix += 1
                used_names.add(name)
                res = run_ml_analysis(pos, outroot / name, neg, config=config)
                results.append(res)
                print(f"✅ {pos} -> {res['output_dir']}"
                      f" (AUC {res['metrics']['auc']:.3f})")

            print(f"✅ Batch ML analysis completed successfully!")
            print(f"   Datasets processed: {len(results)}")
            return 0

        # Single-dataset mode
        negative = negatives[0] if negatives else None
        result = run_ml_analysis(
            positive_file=positives[0],
            output_dir=args.output,
            negative_file=negative,
            config=config
        )

        metrics = result["metrics"]
        metadata = result["metadata"]
        print(f"✅ ML analysis completed successfully!")
        print(f"   Output directory: {result['output_dir']}")
        print(f"   Samples: {metadata['n_samples']} ({metadata['n_positive']} positive, {metadata['n_negative']} negative)")
        print(f"   Features: {metadata['n_features']}")
        print(f"   Accuracy: {metrics['accuracy']:.3f}")
        print(f"   AUC: {metrics['auc']:.3f}")
        print(f"   Top feature importance: {result['feature_importance'][0]['importance']:.3f}" if result['feature_importance'] else "N/A")

        return 0

    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
