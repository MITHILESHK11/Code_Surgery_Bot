"""Documentation Agent - Audits docstrings, comments, and documentation quality"""

import logging
import re
from typing import Dict, Any, List, Optional
from src.models.llm_client import LLMClient

logger = logging.getLogger(__name__)


class DocumentationAgent:
    """
    Audits code documentation quality.

    ROLE: Documentation auditor. Clarity enforcer.
    MODEL: Gemini Flash (best natural language tasks)

    CHECKS:
    - Missing function/class docstrings
    - Unclear or outdated comments
    - Missing parameter documentation (Args/Returns)
    - TODOs and FIXMEs that should be addressed
    - Misleading variable names
    - Missing module-level docstrings
    - Magic string literals with no explanation
    - API contracts not documented
    """

    SYSTEM_PROMPT = """You are a technical writer and senior developer reviewing code documentation quality.
Your job is to identify documentation gaps that would confuse a new developer joining the project.

Check for:
1. Missing function/method docstrings (especially public APIs)
2. Unclear or misleading comments
3. Missing parameter types and descriptions (Args/Returns in Python docstrings)
4. Unresolved TODOs and FIXMEs
5. Undocumented public constants or configuration values
6. Complex algorithms with no explanation
7. Missing module-level docstrings

For each issue found, provide:
- Exact line number (or 0 if file-level)
- Severity (High for public API, Medium for internal, Low for trivial)
- Clear description of what documentation is missing
- A suggested docstring/comment to add

Output ONLY a valid JSON array of documentation issues. No other text."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        """Initialize Documentation Agent"""
        self.llm = llm_client or LLMClient()
        self.logger = logging.getLogger(__name__)

    def audit(self, code: str, filename: str = "code.py") -> List[Dict[str, Any]]:
        """
        Audit code for documentation issues.

        Args:
            code: Source code to audit
            filename: Original filename (used for context)

        Returns:
            List of documentation issues found
        """
        self.logger.info(f"Documentation auditing: {filename}")

        # Skip non-code files
        skip_exts = (".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini")
        if any(filename.endswith(ext) for ext in skip_exts):
            return []

        # Quick static checks (no LLM needed)
        static_issues = self._static_checks(code, filename)

        # LLM-powered deep audit
        llm_issues = self._llm_audit(code, filename)

        # Merge and deduplicate
        all_issues = self._merge_issues(static_issues, llm_issues)
        self.logger.info(f"Found {len(all_issues)} documentation issues in {filename}")
        return all_issues

    def _static_checks(self, code: str, filename: str) -> List[Dict[str, Any]]:
        """Fast static checks without LLM"""
        issues = []
        lines = code.split("\n")

        # Check for TODO/FIXME comments
        for i, line in enumerate(lines, 1):
            line_stripped = line.strip()
            if re.search(r"\b(TODO|FIXME|HACK|XXX|BUG)\b", line_stripped, re.IGNORECASE):
                issues.append({
                    "line": i,
                    "severity": "low",
                    "title": "Unresolved TODO/FIXME",
                    "description": f"Unresolved marker found: `{line_stripped[:80]}`",
                    "suggestion": "Either address this or create a GitHub Issue and remove the comment",
                    "agent": "documentation",
                })

        # Check Python-specific: functions without docstrings
        if filename.endswith(".py"):
            in_class = False
            for i, line in enumerate(lines, 1):
                stripped = line.strip()
                if stripped.startswith("def ") or stripped.startswith("async def "):
                    # Check if next non-empty line is a docstring
                    next_line = ""
                    for j in range(i, min(i + 3, len(lines))):
                        candidate = lines[j].strip() if j < len(lines) else ""
                        if candidate:
                            next_line = candidate
                            break
                    if not (next_line.startswith('"""') or next_line.startswith("'''")):
                        func_name = re.search(r"def\s+(\w+)", stripped)
                        if func_name and not func_name.group(1).startswith("_"):
                            issues.append({
                                "line": i,
                                "severity": "medium",
                                "title": "Missing docstring",
                                "description": f"Public function `{func_name.group(1)}()` has no docstring",
                                "suggestion": f'Add a docstring: """Brief description.\n\nArgs:\n    ...\nReturns:\n    ...\n"""',
                                "agent": "documentation",
                            })

        return issues

    def _llm_audit(self, code: str, filename: str) -> List[Dict[str, Any]]:
        """LLM-powered documentation audit"""
        if not code or len(code.strip()) < 20:
            return []

        # Limit code size to avoid token overflow
        code_snippet = code[:6000] if len(code) > 6000 else code

        prompt = f"""Audit the documentation quality of this code:

File: {filename}
```
{code_snippet}
```

Find documentation issues and return a JSON array.
Format: [{{"line": N, "severity": "high|medium|low", "title": "Issue Title", "description": "...", "suggestion": "..."}}]
Return [] if documentation is adequate."""

        try:
            issues = self.llm.generate_json(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.4,
                max_tokens=2048,
            )
            if not isinstance(issues, list):
                issues = []
            # Tag all issues from LLM
            for issue in issues:
                issue["agent"] = "documentation"
            return issues
        except Exception as e:
            self.logger.error(f"LLM documentation audit error: {e}")
            return []

    def _merge_issues(
        self,
        static_issues: List[Dict],
        llm_issues: List[Dict],
    ) -> List[Dict]:
        """Merge and deduplicate issues from static and LLM checks"""
        seen_lines = set()
        merged = []

        # Priority: static checks first (deterministic), then LLM
        for issue in static_issues + llm_issues:
            line = issue.get("line", 0)
            title = issue.get("title", "")
            key = f"{line}:{title[:30]}"
            if key not in seen_lines:
                seen_lines.add(key)
                merged.append(issue)

        # Sort by line number
        merged.sort(key=lambda x: x.get("line", 0))
        return merged
