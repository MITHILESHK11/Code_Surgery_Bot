"""Coordinator Agent - Orchestrates all agents and resolves conflicts"""

import logging
import json
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor, as_completed

from worker.agents.logic_checker import LogicCheckerAgent
from worker.agents.security_agent import SecurityAgent
from worker.agents.style_agent import StyleAgent
from worker.agents.doc_agent import DocumentationAgent
from worker.llm.client import LLMClient

logger = logging.getLogger(__name__)


class CoordinatorAgent:
    """
    Orchestrates all specialized agents and consolidates findings.

    ROLE: Orchestrator. Task planner. Conflict resolver.

    RESPONSIBILITIES:
    1. Receives structured PR data from PR Analyzer
    2. Decides which agents are relevant for each file
    3. Dispatches tasks to agents in parallel (4 threads)
    4. Collects all agent outputs
    5. Resolves contradictions between agents
    6. Passes consolidated findings to Report Generator
    """

    # File extensions that each agent cares about
    AGENT_FILE_FILTERS = {
        "logic":    {".py", ".js", ".ts", ".go", ".rs", ".java", ".cpp", ".c", ".cs", ".rb", ".php"},
        "security": {".py", ".js", ".ts", ".go", ".rs", ".java", ".cpp", ".c", ".cs", ".rb", ".php",
                     ".sql", ".sh", ".env", ".yml", ".yaml", ".json"},
        "style":    {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java", ".rb", ".cs"},
        "documentation": {".py", ".js", ".ts", ".go", ".rs", ".java", ".rb", ".cs"},
    }

    def __init__(self, llm_client: LLMClient = None):
        """Initialize Coordinator with all sub-agents"""
        self.llm = llm_client or LLMClient()
        self.logic_checker = LogicCheckerAgent(self.llm)
        self.security_agent = SecurityAgent(self.llm)
        self.style_agent = StyleAgent(self.llm)
        self.doc_agent = DocumentationAgent(self.llm)
        self.logger = logging.getLogger(__name__)

    def coordinate(
        self,
        pr_data: Dict[str, Any],
        parallel: bool = True,
        max_workers: int = 4,
    ) -> Dict[str, Any]:
        """
        Coordinate review of all files in PR.

        Args:
            pr_data: PR data from PRAnalyzerAgent
            parallel: Run agents in parallel for speed
            max_workers: Number of parallel threads

        Returns:
            Consolidated findings from all agents
        """
        self.logger.info(f"Coordinator starting review of PR #{pr_data.get('pr_number')}")

        # Filter files for review
        files_to_review = [
            f for f in pr_data.get("processed_files", [])
            if not f.get("is_deleted") and f.get("language") != "unknown"
        ]
        self.logger.info(f"Reviewing {len(files_to_review)} files")

        # Run agents
        if parallel and len(files_to_review) > 0:
            findings = self._review_parallel(files_to_review, max_workers)
        else:
            findings = self._review_sequential(files_to_review)

        # Consolidate and sort findings
        consolidated = self._consolidate_findings(findings)

        return {
            "pr_number": pr_data.get("pr_number"),
            "title": pr_data.get("title"),
            "author": pr_data.get("author"),
            "total_files_reviewed": len(files_to_review),
            "total_additions": pr_data.get("total_additions", 0),
            "total_deletions": pr_data.get("total_deletions", 0),
            "findings": consolidated,
        }

    def _should_run_agent(self, agent_type: str, filename: str) -> bool:
        """Determine if an agent should run on a given file"""
        allowed_exts = self.AGENT_FILE_FILTERS.get(agent_type, set())
        return any(filename.endswith(ext) for ext in allowed_exts)

    def _review_sequential(self, files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Review files sequentially (slower but deterministic)"""
        findings = {"logic": {}, "security": {}, "style": {}, "documentation": {}}

        for file_info in files:
            filename = file_info.get("filename", "")
            patch = file_info.get("patch", "")
            if not patch:
                continue

            self.logger.info(f"Reviewing {filename}")

            if self._should_run_agent("logic", filename):
                findings["logic"][filename] = self.logic_checker.check(patch, filename)
            if self._should_run_agent("security", filename):
                findings["security"][filename] = self.security_agent.scan(patch, filename)
            if self._should_run_agent("style", filename):
                findings["style"][filename] = self.style_agent.review(patch, filename)
            if self._should_run_agent("documentation", filename):
                findings["documentation"][filename] = self.doc_agent.audit(patch, filename)

        return findings

    def _review_parallel(
        self, files: List[Dict[str, Any]], max_workers: int = 4
    ) -> Dict[str, Any]:
        """Review files using parallel agent execution"""
        findings = {"logic": {}, "security": {}, "style": {}, "documentation": {}}

        # Build task list
        tasks = []
        for file_info in files:
            filename = file_info.get("filename", "")
            patch = file_info.get("patch", "")
            if not patch:
                continue
            if self._should_run_agent("logic", filename):
                tasks.append(("logic", filename, patch))
            if self._should_run_agent("security", filename):
                tasks.append(("security", filename, patch))
            if self._should_run_agent("style", filename):
                tasks.append(("style", filename, patch))
            if self._should_run_agent("documentation", filename):
                tasks.append(("documentation", filename, patch))

        self.logger.info(f"Dispatching {len(tasks)} agent tasks in parallel (workers={max_workers})")

        agent_dispatch = {
            "logic": self.logic_checker.check,
            "security": self.security_agent.scan,
            "style": self.style_agent.review,
            "documentation": self.doc_agent.audit,
        }

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {}
            for agent_type, filename, patch in tasks:
                fn = agent_dispatch[agent_type]
                future = executor.submit(fn, patch, filename)
                future_map[future] = (agent_type, filename)

            for future in as_completed(future_map):
                agent_type, filename = future_map[future]
                try:
                    result = future.result(timeout=120)
                    findings[agent_type][filename] = result or []
                except Exception as e:
                    self.logger.error(f"Error running {agent_type} on {filename}: {e}")
                    findings[agent_type][filename] = []

        return findings

    def _consolidate_findings(self, findings: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Consolidate findings from all agents.

        - Deduplicates issues reported by multiple agents
        - Prioritizes by severity
        - Tags each issue with its source agent
        """
        consolidated = []
        issue_hashes: set = set()

        # Process in severity order: security > logic > style > documentation
        for agent_type in ["security", "logic", "style", "documentation"]:
            for filename, issues in findings.get(agent_type, {}).items():
                for issue in issues or []:
                    if not isinstance(issue, dict):
                        continue
                    line = issue.get("line", 0)
                    title = str(issue.get("title", issue.get("description", "")))[:40]
                    issue_hash = f"{filename}:{line}:{title}"

                    if issue_hash not in issue_hashes:
                        issue_hashes.add(issue_hash)
                        consolidated.append({
                            "filename": filename,
                            "agent": agent_type,
                            **issue,
                        })

        # Sort: Critical → High → Medium → Low → Style, then by line
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "style": 4, "refactoring": 5}
        consolidated.sort(
            key=lambda x: (
                severity_order.get(str(x.get("severity", "low")).lower(), 6),
                x.get("line", 9999),
            )
        )

        return consolidated


def create_coordinator(llm_client: LLMClient = None) -> CoordinatorAgent:
    """Factory function to create Coordinator"""
    return CoordinatorAgent(llm_client)
