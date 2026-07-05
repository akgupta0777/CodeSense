import re
import os
import subprocess
from pathlib import Path
from fastapi import APIRouter
from fastapi import HTTPException, status
from codesense.utils.logger import get_logger

logger = get_logger("Ingestion Router")
router = APIRouter(tags=["Ingestion"])

GIT_URL_PATTERN = re.compile(
    r"^(https?://(?:www\.)?github\.com/|git@github\.com:)[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+(\.git)?/?$"
)

@router.post("/ingest")
def ingest_codebase(request:dict):
    print(request)
    return validate_request(request)

def validate_request(request:dict):
    path = request.get("path").strip()
    type = request.get("type").strip()
    path_validation_result = validate_path(path, type)
    return path_validation_result

def validate_path(path:str, type:str):
    result = None
    if type == "Directory":
        result = is_valid_directory_path(path)
        
    elif type == "Git":
        result = is_git_repo_url(path)
    
    else:
        return {
            "is_valid":False,
            "type": "Unknown",
            "path": path,
            "error":"The path provided is neither a valid, readable local directory nor an accessible Git repository."
        }
    
    if result.get("error"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,detail = result["error"])
    
    return result

def is_valid_directory_path(path:str):
    path = Path(path)
    logger.info("Path to dir %s",path)
    try:
        # Does the path exists or Is it even a directory 
        if not path.exists() or not path.is_dir():
            return {
                "is_valid":False,
                "type": "Directory",
                "path": path,
                "error": "The given path either doesn't exist or is invalid"
            }
        
        # Do we have read permissions
        if not os.access(path, os.R_OK):
            return {
                "is_valid":False,
                "type": "Directory",
                "path": path,
                "error": "Codesense doesn't have read permissions to the directory."
            }
        
        return {
                "is_valid":True,
                "type": "Directory",
                "path": path,
                "error": None
            }
    except Exception as exception:
        logger.error("Exception occurred while validation local directory %s", path, exc_info=True)
        return {
            "is_valid":False,
            "type": "Directory",
            "path": path,
            "error": f"Invalid Directory Path {exception.__cause__}"
        }
    
def is_git_repo_url(url:str):
    if not GIT_URL_PATTERN.match(url):
        return {
            "is_valid":False,
            "type": "Git",
            "path": url,
            "error": f"Invalid github repository URL"
        }
    
    try:
        # List down git remotes of the repo to check if it exists
        result = subprocess.run(
            ["git","ls-remote",url],
            capture_output=True,
            text=True,
            timeout=10
        )
        return_code = result.returncode
        return {
            "is_valid":return_code==0,
            "type": "Git",
            "path": url,
            "error": None if return_code==0 else "Git repository doesn't exist."
        }
    except Exception as exception:
        logger.error("Exception occurred while validating git repo url %s", url, exc_info=True)
        return {
            "is_valid":False,
            "type": "Git",
            "path": url,
            "error": f"Invalid github repository url {exception.__cause__}"
        }