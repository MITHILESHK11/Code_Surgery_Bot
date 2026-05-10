"""GitHub PR Fetcher - Integrates with GitHub API to fetch PR data"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from github import Github
from github.GithubException import GithubException
import ast
from pathlib import Path

logger = logging.getLogger(__name__)


class PRFetcher:
    """Fetches and parses GitHub Pull Request data"""

    def __init__(self, github_token: Optional[str] = None):
        """Initialize GitHub client"""
        token = github_token or os.getenv("GITHUB_TOKEN")
        if not token:
            raise ValueError("GitHub token required. Set GITHUB_TOKEN env var.")
        self.github = Github(token)
        self.logger = logging.getLogger(__name__)

    def fetch(self, pr_url: str) -> Dict[str, Any]:
        """
        Fetch PR data from GitHub URL
        
        Args:
            pr_url: GitHub PR URL (e.g., https://github.com/owner/repo/pull/123)
            
        Returns:
            Structured PR data dictionary
        """
        try:
            # Parse URL to extract owner, repo, pr_number
            parts = pr_url.rstrip("/").split("/")
            owner = parts[-4]
            repo_name = parts[-3]
            pr_number = int(parts[-1])

            # Fetch from GitHub
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            pr = repo.get_pull(pr_number)

            # Extract PR metadata
            pr_data = {
                "pr_number": pr_number,
                "title": pr.title,
                "description": pr.body or "",
                "author": pr.user.login,
                "created_at": pr.created_at.isoformat(),
                "updated_at": pr.updated_at.isoformat(),
                "base_branch": pr.base.ref,
                "head_branch": pr.head.ref,
                "commits_count": pr.commits,
                "files": [],
                "total_additions": pr.additions,
                "total_deletions": pr.deletions,
                "changed_files": pr.changed_files,
            }

            # Extract files and diffs
            for file in pr.get_files():
                file_data = {
                    "filename": file.filename,
                    "status": file.status,  # 'added', 'modified', 'deleted', etc.
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "changes": file.changes,
                    "patch": file.patch or "",
                    "previous_filename": file.previous_filename,
                    "raw_url": file.raw_url,
                }

                # Try to fetch full file content
                try:
                    if file.status != "deleted":
                        file_data["content"] = file.blob_url  # Store URL for fetching
                except Exception as e:
                    self.logger.warning(f"Could not fetch content for {file.filename}: {e}")

                pr_data["files"].append(file_data)

            # Extract commit messages
            commit_messages = []
            for commit in pr.get_commits():
                commit_messages.append({
                    "sha": commit.sha[:7],
                    "message": commit.commit.message,
                    "author": commit.commit.author.name,
                })

            pr_data["commits"] = commit_messages

            self.logger.info(f"Successfully fetched PR #{pr_number} from {owner}/{repo_name}")
            return pr_data

        except GithubException as e:
            self.logger.error(f"GitHub API error: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error fetching PR: {e}")
            raise

    def get_file_content(self, repo_url: str, file_path: str, branch: str = "main") -> str:
        """Fetch the raw content of a file from GitHub"""
        try:
            owner, repo_name = repo_url.split("/")[-2:]
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            content = repo.get_contents(file_path, ref=branch)
            return content.decoded_content.decode()
        except Exception as e:
            self.logger.warning(f"Could not fetch {file_path}: {e}")
            return ""

    def post_review(self, pr_url: str, review_comment: str) -> bool:
        """Post review comment on PR"""
        try:
            parts = pr_url.rstrip("/").split("/")
            owner = parts[-4]
            repo_name = parts[-3]
            pr_number = int(parts[-1])

            repo = self.github.get_repo(f"{owner}/{repo_name}")
            pr = repo.get_pull(pr_number)
            pr.create_issue_comment(review_comment)

            self.logger.info(f"Posted review comment on PR #{pr_number}")
            return True
        except Exception as e:
            self.logger.error(f"Could not post review: {e}")
            return False


def parse_python_ast(content: str) -> Dict[str, Any]:
    """Parse Python AST to extract functions, classes, methods"""
    try:
        tree = ast.parse(content)
        functions = []
        classes = []

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append({
                    "name": node.name,
                    "lineno": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node),
                })
            elif isinstance(node, ast.ClassDef):
                classes.append({
                    "name": node.name,
                    "lineno": node.lineno,
                    "docstring": ast.get_docstring(node),
                })

        return {"functions": functions, "classes": classes}
    except SyntaxError as e:
        return {"error": str(e)}
