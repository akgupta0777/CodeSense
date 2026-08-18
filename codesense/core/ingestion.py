import os
from pathlib import Path
import pathspec
from codesense.utils.logger import get_logger
from codesense.constants.constants import DEFAULT_IGNORES

logger = get_logger("core:ingestion")

def get_ignore_spec(path: Path):
    patterns = DEFAULT_IGNORES.copy()
    gitignore_path = path / ".gitignore"
    csignore_path = path / ".csignore"
    
    if gitignore_path.exists():
        try:
            with open(gitignore_path, "r", encoding="utf-8") as f:
                patterns.extend(f.readlines())
        except Exception:
            logger.warning("Couldn't read .gitignore from the repo",exc_info=True)
    
    if csignore_path.exists():
        try:
            with open(csignore_path, "r", encoding="utf-8") as f:
                patterns.extend(f.readlines())
        except Exception:
            logger.warning("Error occurred while accessing .csignore file",exc_info=True) 

    return pathspec.PathSpec.from_lines(pathspec.patterns.GitWildMatchPattern, patterns)

def scan_directory(directory_path:str):
    root = Path(directory_path).resolve()
    spec = get_ignore_spec(root)

    for dir_path, dir_names, filenames in os.walk(root):
        current_dir = Path(dir_path)

        try:
            relative_directory = current_dir.relative_to(root)
        except ValueError:
            continue
        
        dir_names[:] = [
            dir for dir in dir_names
            if not spec.match_file(str(relative_directory / dir) + "/")
        ]

        for file in filenames:
            relative_file = relative_directory / file

            if spec.match_file(str(relative_file)):
                continue

            if file.startswith('.'):
                continue

            yield current_dir / file

def ingest_codebase(path:str):
    logger.info("path is %s",path)
    for file in scan_directory(path):
        print("File :",file)
