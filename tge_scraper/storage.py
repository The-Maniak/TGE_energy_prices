import logging
from pathlib import Path


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def file_exists(path: Path) -> bool:
    """
    Return True if path exists and log that we are skipping it.
    """
    if path.exists():
        logging.info("File already exists, skipping: %s", path)
        return True
    return False