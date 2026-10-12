#!/usr/bin/env python3
"""
RNAelem Use Case 5: Machine Learning Analysis
==============================================

This script demonstrates the machine learning capabilities of RNAelem
using the CatBoost integration for enhanced motif analysis and prediction.

Features:
- Feature extraction from RNAelem outputs
- CatBoost/LightGBM/Random Forest model training
- Feature importance analysis
- Cross-validation and model evaluation

Usage:
    python examples/use_case_5_ml_analysis.py [options]

Example:
    python examples/use_case_5_ml_analysis.py --positive examples/data/positive.fa --output ml_analysis_out
"""

import os
import sys
import subprocess
import argparse
import tempfile
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, accuracy_score, classification_report
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from lib.features import (build_dataset, read_fasta_sequences,  # noqa: E402
                          write_normalized_fasta)

# Optional ML libraries - will use basic sklearn if not available
try:
    from catboost import CatBoostClassifier
    CATBOOST_AVAILABLE = True
except ImportError:
    CATBOOST_AVAILABLE = False
    print("Warning: CatBoost not available, using RandomForest")

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False

def generate_negative_sequences(positive_file, output_file):
    """Generate negative sequences using dishuffle.

    dishuffle.py only understands uppercase A/C/G/U, so the input is
    normalised (upper-case, T -> U) into a temporary FASTA first.
    """
    tmp_fasta = None
    try:
        sequences = read_fasta_sequences(positive_file)
        handle = tempfile.NamedTemporaryFile("w", suffix=".fa", delete=False)
        tmp_fasta = handle.name
        handle.close()
        write_normalized_fasta(tmp_fasta, sequences)

        result = subprocess.run(["dishuffle.py", tmp_fasta],
                                check=True, capture_output=True, text=True)
        with open(output_file, 'w') as f:
            f.write(result.stdout)
        return True
    except Exception as e:
        print(f"Error generating negative sequences: {e}")
        return False
    finally:
        if tmp_fasta:
            try:
                os.remove(tmp_fasta)
            except OSError:
                pass

def train_ml_model(features, labels, model_type="random_forest", output_dir=None):
    """Train a machine learning model on the features."""

    # Handle missing values
    imputer = SimpleImputer(strategy='mean')
    features_imputed = imputer.fit_transform(features)

    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        features_imputed, labels, test_size=0.2, random_state=42, stratify=labels)

    print(f"Training data shape: {X_train.shape}")
    print(f"Test data shape: {X_test.shape}")
    print(f"Class distribution - Positive: {np.sum(y_train)}, Negative: {len(y_train) - np.sum(y_train)}")

    if len(np.unique(y_train)) < 2:
        print("Error: training labels contain a single class; "
              "positive and negative sequence sets are both required.")
        raise ValueError("single-class training data")

    # Select and train model
    if model_type == "catboost" and CATBOOST_AVAILABLE:
        model = CatBoostClassifier(
            iterations=100,
            depth=6,
            learning_rate=0.1,
            verbose=False,
            random_seed=42
        )
    elif model_type == "lightgbm" and LIGHTGBM_AVAILABLE:
        model = LGBMClassifier(
            n_estimators=100,
            random_state=42,
            verbose=-1
        )
    else:
        model = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        )

    print(f"Training {type(model).__name__} model...")
    model.fit(X_train, y_train)

    # Make predictions
    y_pred = model.predict(X_test)
    if len(getattr(model, "classes_", [])) < 2:
        print("Error: model trained on a single class; cannot compute AUC.")
        raise ValueError("single-class model")
    y_pred_proba = model.predict_proba(X_test)[:, 1]

    # Evaluate model
    accuracy = accuracy_score(y_test, y_pred)
    auc_score = roc_auc_score(y_test, y_pred_proba)

    print(f"\nModel Performance:")
    print(f"Accuracy: {accuracy:.3f}")
    print(f"AUC Score: {auc_score:.3f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))

    # Feature importance
    if hasattr(model, 'feature_importances_'):
        feature_importance = model.feature_importances_
        print(f"\nTop 10 Most Important Features:")
        top_indices = np.argsort(feature_importance)[-10:][::-1]
        for i, idx in enumerate(top_indices):
            print(f"  {i+1}. Feature {idx}: {feature_importance[idx]:.4f}")

    # Save results if output directory provided
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Save feature importance
        if hasattr(model, 'feature_importances_'):
            importance_df = pd.DataFrame({
                'Feature': [f'feature_{i}' for i in range(len(feature_importance))],
                'Importance': feature_importance
            })
            importance_df = importance_df.sort_values('Importance', ascending=False)
            importance_df.to_csv(output_path / "feature_importance.csv", index=False)
            print(f"Feature importance saved to {output_path / 'feature_importance.csv'}")

        # Save model performance
        results = {
            'model_type': type(model).__name__,
            'accuracy': accuracy,
            'auc_score': auc_score,
            'train_size': len(X_train),
            'test_size': len(X_test)
        }

        results_df = pd.DataFrame([results])
        results_df.to_csv(output_path / "model_performance.csv", index=False)
        print(f"Model performance saved to {output_path / 'model_performance.csv'}")

    return model, accuracy, auc_score

def main():
    parser = argparse.ArgumentParser(
        description="RNAelem machine learning analysis")

    parser.add_argument("--positive", "-p",
                       default="examples/data/positive.fa",
                       help="Input FASTA file with positive sequences")
    parser.add_argument("--negative", "-n",
                       help="Input FASTA file with negative sequences (optional)")
    parser.add_argument("--output", "-o",
                       default="ml_analysis_out",
                       help="Output directory name")
    parser.add_argument("--model-type", choices=["catboost", "lightgbm", "random_forest"],
                       default="random_forest",
                       help="Machine learning model type")
    parser.add_argument("--force", "-F", action="store_true",
                       help="Force overwrite output directory")

    args = parser.parse_args()

    # Check if input files exist
    if not Path(args.positive).exists():
        print(f"Error: Positive sequences file {args.positive} not found!")
        return 1

    # Check if output directory exists
    if Path(args.output).exists() and not args.force:
        print(f"Error: Output directory {args.output} exists! Use --force to overwrite.")
        return 1

    print("=" * 60)
    print("RNAelem Machine Learning Analysis")
    print("=" * 60)

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate negative sequences if not provided
    negative_file = args.negative
    if not negative_file:
        negative_file = output_dir / "negative.fa"
        print(f"Generating negative sequences using dishuffle...")
        if not generate_negative_sequences(args.positive, negative_file):
            print("Failed to generate negative sequences!")
            return 1

    # Build labelled k-mer features directly from the sequences.
    # (kmer-psp.py cannot be used here: with two inputs it emits only the
    # positive set, so the labels collapse to a single class.)
    print("Extracting k-mer features...")
    try:
        features, labels, feature_names = build_dataset(args.positive, str(negative_file))
    except Exception as e:
        print(f"Error: failed to build features: {e}")
        return 1

    if len(features) == 0:
        print("Error: No features extracted!")
        return 1

    with open(output_dir / "features.csv", "w") as f:
        f.write("label," + ",".join(feature_names) + "\n")
        for label, row in zip(labels, features):
            f.write(str(int(label)) + "," + ",".join(f"{v:.6f}" for v in row) + "\n")

    print(f"Extracted {len(features)} samples with {features.shape[1]} features")
    print(f"Class distribution: {np.sum(labels)} positive, {len(labels) - np.sum(labels)} negative")

    # Train machine learning model
    print(f"\nRequested model type: {args.model_type}")
    model, accuracy, auc_score = train_ml_model(
        features, labels, args.model_type, args.output)

    print("\n" + "=" * 60)
    print("Machine Learning Analysis Completed!")
    print("=" * 60)
    print(f"Final Results:")
    print(f"  Model Type: {args.model_type}")
    print(f"  Accuracy: {accuracy:.3f}")
    print(f"  AUC Score: {auc_score:.3f}")
    print(f"  Output Directory: {args.output}")

    return 0

if __name__ == "__main__":
    sys.exit(main())