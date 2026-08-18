API_NAME = "CodeSense API"
# Default patterns we NEVER want to scan, even if there is no .gitignore
DEFAULT_IGNORES = [
    ".git/",
    ".svn/",
    "node_modules/",
    "__pycache__/",
    "venv/",
    ".venv/",
    "*.pyc",
    "*.pyo",
    "*.egg-info/",
    "dist/",
    "build/",
    ".idea/",
    ".vscode/",
    ".github/"
]