"""PR Analyzer Agent - Entry point that fetches and structures GitHub PR data"""

import logging
from typing import Dict, Any
from src.github.pr_fetcher import PRFetcher, parse_python_ast

logger = logging.getLogger(__name__)


class PRAnalyzerAgent:
    """
    Fetches PR data from GitHub and structures it for downstream agents.
    
    ROLE: Entry point. GitHub API handler. Data extractor.
    INPUT: GitHub PR URL + access token
    OUTPUT: Structured JSON { files, diffs, metadata, ast_nodes }
    TOOLS: PyGithub, GitHub REST API v3, tree-sitter, Python AST
    """

    def __init__(self, github_token: str = None):
        """Initialize PR Analyzer with GitHub client"""
        self.fetcher = PRFetcher(github_token)
        self.logger = logging.getLogger(__name__)

    def analyze(self, pr_url: str) -> Dict[str, Any]:
        """
        Analyze a PR and extract structured data
        
        Args:
            pr_url: GitHub PR URL
            
        Returns:
            Structured PR analysis dictionary
        """
        self.logger.info(f"Starting PR analysis for: {pr_url}")
        
        # Fetch PR from GitHub
        pr_data = self.fetcher.fetch(pr_url)
        
        # Process each file
        processed_files = []
        for file_info in pr_data.get("files", []):
            processed_file = self._process_file(file_info)
            processed_files.append(processed_file)
        
        pr_data["processed_files"] = processed_files
        
        self.logger.info(f"PR analysis complete. Analyzed {len(processed_files)} files.")
        return pr_data

    def _process_file(self, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Process individual file information"""
        filename = file_info.get("filename", "")
        patch = file_info.get("patch", "")
        
        processed = {
            "filename": filename,
            "status": file_info.get("status"),
            "additions": file_info.get("additions", 0),
            "deletions": file_info.get("deletions", 0),
            "changes": file_info.get("changes", 0),
            "patch": patch,
            "language": self._detect_language(filename),
            "is_deleted": file_info.get("status") == "deleted",
        }
        
        # Parse code structure if Python file
        if filename.endswith(".py") and patch:
            try:
                # Extract the new code from patch
                new_code = self._extract_new_code(patch)
                if new_code:
                    ast_info = parse_python_ast(new_code)
                    processed["ast_info"] = ast_info
            except Exception as e:
                self.logger.warning(f"Could not parse AST for {filename}: {e}")
        
        return processed

    @staticmethod
    def _detect_language(filename: str) -> str:
        """Detect programming language from filename"""
        ext_to_lang = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".go": "go",
            ".rs": "rust",
            ".java": "java",
            ".cpp": "cpp",
            ".c": "c",
            ".h": "c",
            ".cs": "csharp",
            ".rb": "ruby",
            ".php": "php",
            ".sql": "sql",
            ".sh": "shell",
        }
        
        for ext, lang in ext_to_lang.items():
            if filename.endswith(ext):
                return lang
        
        return "unknown"

    @staticmethod
    def _extract_new_code(patch: str) -> str:
        """Extract new code from unified diff patch"""
        lines = []
        for line in patch.split("\n"):
            # Lines starting with + are additions
            if line.startswith("+") and not line.startswith("+++"):
                lines.append(line[1:])
        return "\n".join(lines)


def create_pr_analyzer(github_token: str = None) -> PRAnalyzerAgent:
    """Factory function to create PR Analyzer agent"""
    return PRAnalyzerAgent(github_token)
