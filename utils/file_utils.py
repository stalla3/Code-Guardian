"""File system utilities."""

import os
from pathlib import Path
from typing import List, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


def find_python_files(directory: str, exclude_dirs: Optional[List[str]] = None) -> List[str]:
    """
    Recursively find all Python files in a directory.

    Args:
        directory: Root directory to search
        exclude_dirs: List of directory names to exclude (e.g., ['venv', '.git'])

    Returns:
        List of absolute file paths
    """
    if exclude_dirs is None:
        exclude_dirs = [
            ".git",
            "__pycache__",
            "venv",
            "env",
            ".venv",
            "node_modules",
            ".pytest_cache",
            ".mypy_cache",
            "dist",
            "build",
            "egg-info",
        ]

    python_files: List[str] = []
    directory_path = Path(directory)

    if not directory_path.exists():
        logger.warning(f"Directory does not exist: {directory}")
        return python_files

    try:
        for root, dirs, files in os.walk(directory):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]

            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    python_files.append(os.path.abspath(file_path))

        logger.info(f"Found {len(python_files)} Python files in {directory}")
        return python_files

    except Exception as e:
        logger.error(f"Error finding Python files: {e}")
        return python_files


def read_file_safe(file_path: str, encoding: str = "utf-8") -> Optional[str]:
    """
    Safely read a file with error handling.

    Args:
        file_path: Path to the file
        encoding: File encoding

    Returns:
        File contents or None if error
    """
    try:
        with open(file_path, "r", encoding=encoding) as f:
            return f.read()
    except UnicodeDecodeError:
        logger.warning(f"Could not decode {file_path} as {encoding}, trying latin-1")
        try:
            with open(file_path, "r", encoding="latin-1") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return None
    except Exception as e:
        logger.error(f"Error reading file {file_path}: {e}")
        return None


def extract_repo_name(repo_path: str) -> str:
    """
    Extract repository name from path.

    Args:
        repo_path: Repository path or URL

    Returns:
        Repository name
    """
    if "/" in repo_path:
        return repo_path.rstrip("/").split("/")[-1]
    return repo_path

