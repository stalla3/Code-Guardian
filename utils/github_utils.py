"""GitHub repository utilities."""

import os
import tempfile
import subprocess
from typing import Optional
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)


def is_github_url(url: str) -> bool:
    """
    Check if a string is a GitHub URL.

    Args:
        url: String to check

    Returns:
        True if it's a GitHub URL
    """
    return url.startswith("https://github.com/") or url.startswith("git@github.com:")


def clone_repo(
    repo_url: str, target_dir: Optional[str] = None, depth: int = 1
) -> Optional[str]:
    """
    Clone a GitHub repository to a temporary or specified directory.

    Args:
        repo_url: GitHub repository URL
        target_dir: Optional target directory (creates temp dir if not provided)
        depth: Git clone depth (1 for shallow clone)

    Returns:
        Path to cloned repository or None if error
    """
    try:
        if target_dir is None:
            target_dir = tempfile.mkdtemp(prefix="codeguardian_")
        else:
            os.makedirs(target_dir, exist_ok=True)

        # Normalize GitHub URL
        if repo_url.startswith("https://github.com/"):
            if not repo_url.endswith(".git"):
                repo_url = repo_url + ".git"

        logger.info(f"Cloning repository {repo_url} to {target_dir}")

        # Clone repository
        cmd = ["git", "clone", "--depth", str(depth), repo_url, target_dir]
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )

        if result.returncode != 0:
            logger.error(f"Git clone failed: {result.stderr}")
            return None

        logger.info(f"Successfully cloned repository to {target_dir}")
        return target_dir

    except subprocess.TimeoutExpired:
        logger.error("Git clone timed out")
        return None
    except Exception as e:
        logger.error(f"Error cloning repository: {e}")
        return None

