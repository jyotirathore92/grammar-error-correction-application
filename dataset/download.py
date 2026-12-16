"""Loads the raw Kaggle dataset, downloading it only if it is not in data/raw/."""
import shutil
from pathlib import Path

import kagglehub
import pandas as pd

# The version is fixed, so that everyone gets the same rows.
DATASET = "pranav082001/grammaratical-error-correction-dataset/versions/1"
FILES = ["train_updated.csv", "eval_updated.csv"]
RAW_FOLDER = Path(__file__).resolve().parent.parent / "data" / "raw"


def get_file(name):
    """Return the path of one raw file, downloading it first if it is missing."""
    path = RAW_FOLDER / name
    if not path.exists():
        # kagglehub saves to its own cache in the home folder, so copy it from there.
        downloaded = kagglehub.dataset_download(DATASET, path=name)
        RAW_FOLDER.mkdir(parents=True, exist_ok=True)
        shutil.copy(downloaded, path)
    return path


def load_raw():
    """Return the rows of both files, with a "file" column saying where each came from."""
    tables = [pd.read_csv(get_file(name)).assign(file=name) for name in FILES]
    return pd.concat(tables, ignore_index=True)
