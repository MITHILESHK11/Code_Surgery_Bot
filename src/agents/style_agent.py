"""Style & Quality Agent - Enforces coding standards and maintainability"""

import logging
from typing import Dict, Any, List
from src.models.llm_client import LLMClient

logger = logging.getLogger(__name__)


class StyleAgent:
    """
    Enforces code style, quality, and maintainability standards.
    
    ROLE: Code quality enforcer. Maintainability auditor.
    MODEL: Mistral-7B-Instruct (fast, good at style tasks)
    
    CHECKS:
    - Naming convention consistency (camelCase vs snake_case)
    - Function complexity (>50 lines → suggest split)
    - Code duplication (DRY violations)
    - Magic numbers (hardcoded values)
    - Complex conditionals
    - Import organization
    - Unused imports / commented-out code
    - Missing type hints
    """

    SYSTEM_PROMPT = """You are a senior code reviewer focused on code quality and maintainability.
Your job is to review code for style, clarity, and best practices.

Focus on:
1. Naming conventions - consistency, clarity, descriptiveness
2. Function complexity - functions >50 lines should be split
3. Code duplication - apply DRY principle
4. Magic numbers - hardcoded values should be named constants
5. Complex conditionals - simplify with helper methods
6. Import organization - sort, group, remove unused
7. Commented-out code - should be removed
8. Type hints - Python type annotations improve clarity
9. Docstring quality - clear documentation
10. Function parameters - too many params? Use dataclass

For each issue found, provide:
- Exact line number
- Severity (Style/Refactoring/Warning)
- Clear description
- Before/after code example

Output as valid JSON array of style suggestions."""

    def __init__(self, llm_client: LLMClient = None):
        """Initialize Style Agent"""
        self.llm = llm_client or LLMClient()
        self.logger = logging.getLogger(__name__)

    def review(self, code: str, filename: str = "code.py") -> List[Dict[str, Any]]:
        """
        Review code for style and quality issues
        
        Args:
            code: Source code to review
            filename: Original filename (for context)
            
        Returns:
            List of style suggestions
        """
        self.logger.info(f"Style reviewing {filename}")
        
        prompt = f"""Review the following code for style, quality, and maintainability issues:

File: {filename}
```
{code}
```

Identify style violations and suggest improvements.
Return a JSON array with style suggestions.
Format: [{{"line": N, "type": "complexity|naming|duplication|magic_number", "severity": "style", "description": "...", "before": "...", "after": "..."}}]"""

        try:
            suggestions = self.llm.generate_json(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.5,
                max_tokens=2048,
            )
            
            # Ensure it's a list
            if isinstance(suggestions, dict) and "suggestions" in suggestions:
                suggestions = suggestions["suggestions"]
            elif not isinstance(suggestions, list):
                suggestions = [suggestions] if suggestions else []
            
            self.logger.info(f"Found {len(suggestions)} style issues in {filename}")
            return suggestions

        except Exception as e:
            self.logger.error(f"Error in style review: {e}")
            return []

    def review_batch(self, files: List[Dict[str, str]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Review multiple files for style issues
        
        Args:
            files: List of {"code": "...", "filename": "..."} dicts
            
        Returns:
            Dict mapping filename to list of style suggestions
        """
        results = {}
        for file_info in files:
            code = file_info.get("code", "")
            filename = file_info.get("filename", "unknown")
            results[filename] = self.review(code, filename)
        
        return results

    @staticmethod
    def detect_duplication(code: str) -> List[Dict[str, Any]]:
        """Detect duplicate code blocks"""
        duplication_issues = []
        lines = code.split("\n")
        
        # Simple duplication detection: find repeated lines
        line_counts = {}
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and len(stripped) > 20:  # Only look at substantial lines
                if stripped not in line_counts:
                    line_counts[stripped] = []
                line_counts[stripped].append(i + 1)
        
        # Find lines that appear multiple times
        for line, occurrences in line_counts.items():
            if len(occurrences) > 1:
                duplication_issues.append({
                    "type": "duplication",
                    "lines": occurrences,
                    "severity": "medium",
                    "description": f"Line appears {len(occurrences)} times (DRY violation)",
                    "code": line,
                })
        
        return duplication_issues


def create_style_agent(llm_client: LLMClient = None) -> StyleAgent:
    """Factory function to create Style Agent"""
    return StyleAgent(llm_client)
