"""Security Agent - Detects security vulnerabilities (OWASP Top 10 + more)"""

import logging
from typing import Dict, Any, List
from src.models.llm_client import LLMClient

logger = logging.getLogger(__name__)


class SecurityAgent:
    """
    Detects security vulnerabilities and potential exploits.
    
    ROLE: Vulnerability scanner. Security enforcer.
    MODEL: Llama-2-70B-Chat
    
    DETECTS (OWASP Top 10 + more):
    - SQL injection vulnerabilities
    - Hardcoded credentials & API keys
    - XSS vulnerabilities
    - Insecure dependencies (cross-check with CVE)
    - SSRF & path traversal risks
    - Authentication/authorization gaps
    - Sensitive data in logs
    - Deprecated/insecure crypto functions
    - Command injection risks
    - Open redirect vulnerabilities
    
    SEVERITY SCALE:
    - Critical: Remote code execution, data breach, auth bypass
    - High: Local privilege escalation, significant data exposure
    - Medium: Information disclosure, account takeover risk
    - Low: Potential attack vector, defense-in-depth issue
    """

    SYSTEM_PROMPT = """You are an application security expert and penetration tester.
Your job is to review code for security vulnerabilities and potential exploits.

Focus on OWASP Top 10 and common security issues:
1. Injection (SQL, Command, LDAP)
2. Broken Authentication
3. Sensitive Data Exposure
4. XML External Entities (XXE)
5. Broken Access Control
6. Security Misconfiguration
7. XSS (Cross-Site Scripting)
8. Insecure Deserialization
9. Using Components with Known Vulnerabilities
10. Insufficient Logging & Monitoring

Also check for:
- Hardcoded credentials, API keys, secrets
- Unsafe crypto (MD5, SHA1, DES)
- Path traversal & directory traversal
- SSRF (Server-Side Request Forgery)
- Insecure random number generation
- Race conditions in security-critical code

For each vulnerability, provide:
- Exact line number
- Severity (Critical/High/Medium/Low)
- CVSS score (if applicable)
- Detailed security risk explanation
- Remediation code example

Output as valid JSON array of security findings."""

    def __init__(self, llm_client: LLMClient = None):
        """Initialize Security Agent"""
        self.llm = llm_client or LLMClient()
        self.logger = logging.getLogger(__name__)

    def scan(self, code: str, filename: str = "code.py") -> List[Dict[str, Any]]:
        """
        Scan code for security vulnerabilities
        
        Args:
            code: Source code to scan
            filename: Original filename (for context)
            
        Returns:
            List of security issues found
        """
        self.logger.info(f"Security scanning {filename}")
        
        prompt = f"""Perform a comprehensive security audit of the following code:

File: {filename}
```
{code}
```

Identify all security vulnerabilities and potential exploits.
Return a JSON array with security findings.
Format: [{{"line": N, "severity": "CRITICAL", "title": "...", "cvss": 9.0, "description": "...", "fix": "..."}}]"""

        try:
            vulnerabilities = self.llm.generate_json(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.3,  # Very low temp for security
                max_tokens=2048,
            )
            
            # Ensure it's a list
            if isinstance(vulnerabilities, dict) and "vulnerabilities" in vulnerabilities:
                vulnerabilities = vulnerabilities["vulnerabilities"]
            elif not isinstance(vulnerabilities, list):
                vulnerabilities = [vulnerabilities] if vulnerabilities else []
            
            self.logger.info(f"Found {len(vulnerabilities)} security issues in {filename}")
            return vulnerabilities

        except Exception as e:
            self.logger.error(f"Error in security scan: {e}")
            return []

    def scan_batch(self, files: List[Dict[str, str]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Scan multiple files for security issues
        
        Args:
            files: List of {"code": "...", "filename": "..."} dicts
            
        Returns:
            Dict mapping filename to list of security issues
        """
        results = {}
        for file_info in files:
            code = file_info.get("code", "")
            filename = file_info.get("filename", "unknown")
            results[filename] = self.scan(code, filename)
        
        return results

    def check_dependencies(self, requirements: str) -> List[Dict[str, Any]]:
        """
        Check dependencies for known vulnerabilities
        
        Args:
            requirements: Content of requirements.txt or package.json
            
        Returns:
            List of vulnerable dependencies
        """
        self.logger.info("Checking dependencies for known CVEs")
        
        prompt = f"""Check the following dependencies for known security vulnerabilities (CVEs):

{requirements}

For each vulnerable package found, provide:
- Package name and version
- CVE ID and score
- Vulnerability description
- Recommended version to upgrade to

Return as JSON array."""

        try:
            vulnerabilities = self.llm.generate_json(
                prompt=prompt,
                system_prompt="You are a security expert. Identify vulnerable packages.",
                temperature=0.3,
                max_tokens=1024,
            )
            
            if isinstance(vulnerabilities, dict) and "vulnerabilities" in vulnerabilities:
                vulnerabilities = vulnerabilities["vulnerabilities"]
            elif not isinstance(vulnerabilities, list):
                vulnerabilities = [vulnerabilities] if vulnerabilities else []
            
            return vulnerabilities

        except Exception as e:
            self.logger.error(f"Error checking dependencies: {e}")
            return []


def create_security_agent(llm_client: LLMClient = None) -> SecurityAgent:
    """Factory function to create Security Agent"""
    return SecurityAgent(llm_client)
