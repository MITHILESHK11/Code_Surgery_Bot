"""Logic Checker Agent - Finds bugs, null pointers, logic errors"""

import logging
from typing import Dict, Any, List
from src.models.llm_client import LLMClient

logger = logging.getLogger(__name__)


class LogicCheckerAgent:
    """
    Detects logical errors and bugs in code.
    
    ROLE: Bug hunter. Correctness enforcer.
    MODEL: DeepSeek-Coder-33B-Instruct
    
    DETECTS:
    - Null pointer / undefined variable risks
    - Off-by-one errors in loops
    - Missing error handling (try/catch gaps)
    - Wrong return types
    - Unreachable code blocks
    - Infinite loop risks
    - Race conditions in async code
    - Edge case violations
    - Memory leaks
    """

    SYSTEM_PROMPT = """You are a senior software engineer specializing in code correctness and bug detection.
Your job is to carefully review code changes and identify potential bugs, logic errors, and edge cases.

Focus on:
1. Null pointer / undefined variable risks
2. Off-by-one errors in loops
3. Missing error handling (try/catch gaps)
4. Wrong return types or missing returns
5. Unreachable code blocks
6. Infinite loop risks
7. Race conditions in async code
8. Edge case violations (empty inputs, negative numbers, etc.)
9. Memory leaks (unclosed connections, resources)

For each issue found, provide:
- Exact line number
- Severity (Critical/High/Medium/Low)
- Clear explanation of the issue
- Suggested fix with code example

Output as valid JSON array of issues."""

    def __init__(self, llm_client: LLMClient = None):
        """Initialize Logic Checker Agent"""
        self.llm = llm_client or LLMClient()
        self.logger = logging.getLogger(__name__)

    def check(self, code: str, filename: str = "code.py") -> List[Dict[str, Any]]:
        """
        Check code for logical errors
        
        Args:
            code: Source code to check
            filename: Original filename (for context)
            
        Returns:
            List of issues found
        """
        self.logger.info(f"Logic checking {filename}")
        
        prompt = f"""Review the following code for logical errors, bugs, and edge cases:

File: {filename}
```
{code}
```

Identify all potential bugs and logic errors. Return a JSON array with issues.
Format: [{{"line": N, "severity": "HIGH", "title": "...", "description": "...", "fix": "..."}}]"""

        try:
            issues = self.llm.generate_json(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.5,  # Lower temp for consistency
                max_tokens=2048,
            )
            
            # Ensure it's a list
            if isinstance(issues, dict) and "issues" in issues:
                issues = issues["issues"]
            elif not isinstance(issues, list):
                issues = [issues] if issues else []
            
            self.logger.info(f"Found {len(issues)} logic issues in {filename}")
            return issues

        except Exception as e:
            self.logger.error(f"Error in logic check: {e}")
            return []

    def check_batch(self, files: List[Dict[str, str]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Check multiple files for logic errors
        
        Args:
            files: List of {"code": "...", "filename": "..."} dicts
            
        Returns:
            Dict mapping filename to list of issues
        """
        results = {}
        for file_info in files:
            code = file_info.get("code", "")
            filename = file_info.get("filename", "unknown")
            results[filename] = self.check(code, filename)
        
        return results


def create_logic_checker(llm_client: LLMClient = None) -> LogicCheckerAgent:
    """Factory function to create Logic Checker agent"""
    return LogicCheckerAgent(llm_client)
