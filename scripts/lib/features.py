"""K-mer feature extraction shared by the RNAelem ML scripts.

Contract
--------
* features = fixed-length vector of k-mer frequencies for k in {1, 2, 3}
  over the alphabet A/C/G/U (T is folded to U); total length 4 + 16 + 64 = 84.
  Each k-mer count is divided by the number of windows of that size, so vectors
  are length-independent and comparable across sequences.
* labels are derived from the source file (positives -> 1, negatives -> 0),
  never from sequence position.
"""
import itertools
from pathlib import Path
from typing import List, Sequence, Tuple, Union

import numpy as np

ALPHABET = "ACGU"
K_VALUES = (1, 2, 3)


def normalize_sequence(seq: str) -> str:
    """Upper-case a sequence and fold T into U."""
    return seq.upper().replace("T", "U")


def kmer_feature_names() -> List[str]:
    """Ordered k-mer names matching the columns of ``featurize_sequences``."""
    names: List[str] = []
    for k in K_VALUES:
        names.extend("".join(t) for t in itertools.product(ALPHABET, repeat=k))
    return names


def featurize_sequences(sequences: Sequence[str]) -> np.ndarray:
    """Return an (n_sequences, n_features) matrix of normalised k-mer counts."""
    names = kmer_feature_names()
    index = {name: i for i, name in enumerate(names)}
    rows = []
    for seq in sequences:
        s = normalize_sequence(seq)
        vec = np.zeros(len(names), dtype=float)
        for k in K_VALUES:
            denominator = max(len(s) - k + 1, 1)
            for i in range(len(s) - k + 1):
                j = index.get(s[i:i + k])
                if j is not None:
                    vec[j] += 1.0 / denominator
        rows.append(vec)
    if not rows:
        return np.zeros((0, len(names)), dtype=float)
    return np.asarray(rows, dtype=float)


def read_fasta_sequences(path: Union[str, Path]) -> List[str]:
    """Read bare sequences (without headers) from a FASTA file."""
    sequences: List[str] = []
    buf: List[str] = []
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if buf:
                    sequences.append("".join(buf))
                    buf = []
            else:
                buf.append(line)
    if buf:
        sequences.append("".join(buf))
    return sequences


def write_normalized_fasta(path: Union[str, Path], sequences: Sequence[str],
                           prefix: str = "seq") -> None:
    """Write sequences as an upper-case (T -> U) FASTA file.

    External tools such as dishuffle.py only understand the ACGU alphabet.
    """
    with open(path, "w") as handle:
        for index, seq in enumerate(sequences, 1):
            handle.write(f">{prefix}{index}\n{normalize_sequence(seq)}\n")


def build_dataset(positive_file: Union[str, Path],
                  negative_file: Union[str, Path]) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """Build a labelled k-mer dataset from a positive and a negative FASTA file."""
    positives = read_fasta_sequences(positive_file)
    negatives = read_fasta_sequences(negative_file)
    if not positives:
        raise ValueError(f"No sequences found in positive file: {positive_file}")
    if not negatives:
        raise ValueError(f"No sequences found in negative file: {negative_file}")

    names = kmer_feature_names()
    features = np.vstack([featurize_sequences(positives), featurize_sequences(negatives)])
    labels = np.array([1] * len(positives) + [0] * len(negatives))
    return features, labels, names
