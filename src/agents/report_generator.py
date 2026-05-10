"""Report Generator Agent — Synthesizes all findings into final review"""

import logging
from typing import Dict, Any, List
from jinja2 import Template
from src.models.llm_client import LLMClient

logger = logging.getLogger(__name__)


class ReportGeneratorAgent:
    """
    Synthesizes findings from all agents into a human-readable review report.

    ROLE: Synthesizer. Writer. Verdict decider.

    RESPONSIBILITIES:
    1. Takes consolidated findings from Coordinator
    2. Calculates quality score (0-100) based on weighted severities
    3. Groups issues by agent type and severity
    4. Generates corrected code snippets via LLM
    5. Produces final verdict: Approve / Request Changes / Reject
    6. Renders GitHub-compatible Markdown
    """

    QUALITY_SCORE_FORMULA = {
        "critical": -20,
        "high": -10,
        "medium": -5,
        "low": -2,
        "style": -1,
        "refactoring": -1,
    }

    VERDICT_RULES = {
        "approve": lambda score: score >= 80,
        "request_changes": lambda score: 50 <= score < 80,
        "reject": lambda score: score < 50,
    }

    REPORT_TEMPLATE = """# 🔬 Code Surgery Bot Review — PR #{{ pr_number }}

**Title:** {{ pr_title }}
**Author:** @{{ pr_author }}
**Files Reviewed:** {{ total_files }} &nbsp; | &nbsp; **Changes:** +{{ additions }}/-{{ deletions }}

---

## 📊 Overall Score

```
Score: {{ score }}/100  {{ verdict_emoji }}  {{ verdict_label }}
```

### Issue Summary

| Agent | Issues | Severity |
|-------|--------|----------|
| 🔒 Security | {{ security_count }} | {% if security_count > 0 %}⚠️{% else %}✅{% endif %} |
| 🔍 Logic | {{ logic_count }} | {% if logic_count > 0 %}⚠️{% else %}✅{% endif %} |
| ✨ Style & Quality | {{ style_count }} | {% if style_count > 0 %}📝{% else %}✅{% endif %} |
| 📝 Documentation | {{ doc_count }} | {% if doc_count > 0 %}📝{% else %}✅{% endif %} |
| **Total** | **{{ total_count }}** | — |

**Severity Breakdown:** 🔴 Critical: `{{ critical_count }}` &nbsp; 🟠 High: `{{ high_count }}` &nbsp; 🟡 Medium: `{{ medium_count }}` &nbsp; 🟢 Low: `{{ low_count }}`

---
{% if critical_issues %}
## 🚨 Critical Issues ({{ critical_issues|length }})

> These must be fixed before merging.

{% for issue in critical_issues %}
### ❌ `{{ issue.filename }}` — Line {{ issue.line or '?' }}
**{{ issue.title or issue.description or 'Critical Issue' }}**

{{ issue.description or '' }}

{% if issue.fix %}
**Suggested Fix:**
```
{{ issue.fix }}
```
{% endif %}
---
{% endfor %}
{% endif %}

---

## 🔒 Security Analysis
{% if security_issues %}
{% for issue in security_issues %}

#### `{{ issue.filename }}` — Line {{ issue.line or '?' }} · **[{{ issue.severity|upper if issue.severity else 'MEDIUM' }}]**

**{{ issue.title or 'Security Issue' }}**

{{ issue.description or '' }}

{% if issue.cvss %}CVSS Score: `{{ issue.cvss }}`{% endif %}

{% if issue.fix %}
```python
{{ issue.fix }}
```
{% endif %}
{% endfor %}
{% else %}
✅ No security vulnerabilities detected.
{% endif %}

---

## 🔍 Logic & Bug Analysis
{% if logic_issues %}
{% for issue in logic_issues %}

#### `{{ issue.filename }}` — Line {{ issue.line or '?' }} · **[{{ issue.severity|upper if issue.severity else 'HIGH' }}]**

**{{ issue.title or 'Logic Issue' }}**

{{ issue.description or '' }}

{% if issue.fix %}
```
{{ issue.fix }}
```
{% endif %}
{% endfor %}
{% else %}
✅ No logic errors or bugs detected.
{% endif %}

---

## ✨ Style & Quality
{% if style_issues %}
{% for issue in style_issues[:12] %}

#### `{{ issue.filename }}` — Line {{ issue.line or '?' }}

**{{ issue.title or issue.type or 'Style Issue' }}**

{{ issue.description or '' }}

{% if issue.before and issue.after %}
**Before:**
```
{{ issue.before }}
```
**After:**
```
{{ issue.after }}
```
{% elif issue.fix %}
```
{{ issue.fix }}
```
{% endif %}
{% endfor %}
{% if style_issues|length > 12 %}
> ℹ️ *...and {{ style_issues|length - 12 }} more style suggestions (run with `depth=deep` to see all)*
{% endif %}
{% else %}
✅ Code style looks great!
{% endif %}

---

## 📝 Documentation Quality
{% if doc_issues %}
{% for issue in doc_issues[:8] %}

#### `{{ issue.filename }}` — Line {{ issue.line or '?' }}

**{{ issue.title or 'Documentation Issue' }}**

{{ issue.description or '' }}

{% if issue.suggestion %}
**Suggested addition:**
```python
{{ issue.suggestion }}
```
{% endif %}
{% endfor %}
{% if doc_issues|length > 8 %}
> ℹ️ *...and {{ doc_issues|length - 8 }} more documentation suggestions*
{% endif %}
{% else %}
✅ Documentation looks adequate.
{% endif %}

---

## ✅ Final Verdict: {{ verdict_label }}

{% if verdict == "approve" %}
> 🟢 **This PR is ready to merge.** All critical checks passed. Great work!
{% elif verdict == "request_changes" %}
> 🟡 **Please address the issues above before merging.**
> Focus on: {% if security_count > 0 %}Security ({{ security_count }} issues){% endif %}{% if logic_count > 0 %}, Logic ({{ logic_count }} issues){% endif %}
{% else %}
> 🔴 **This PR needs significant rework.** {{ critical_count }} critical issue(s) must be resolved before merge.
{% endif %}

---

*Generated by [🔬 Code Surgery Bot](https://github.com/MITHILESHK11/code-surgery-bot) — AMD Developer Hackathon 2025*
*Powered by AMD MI300X + ROCm + CrewAI + Gemini Flash*
"""

    def __init__(self, llm_client: LLMClient = None):
        """Initialize Report Generator"""
        self.llm = llm_client or LLMClient()
        self.logger = logging.getLogger(__name__)

    def generate(self, consolidated_findings: Dict[str, Any]) -> str:
        """
        Generate final review report.

        Args:
            consolidated_findings: Output from CoordinatorAgent.coordinate()

        Returns:
            Full Markdown review report as string
        """
        self.logger.info(f"Generating report for PR #{consolidated_findings.get('pr_number')}")

        findings = consolidated_findings.get("findings", [])

        # Split by agent type
        security_issues = [f for f in findings if f.get("agent") == "security"]
        logic_issues = [f for f in findings if f.get("agent") == "logic"]
        style_issues = [f for f in findings if f.get("agent") == "style"]
        doc_issues = [f for f in findings if f.get("agent") == "documentation"]

        # Severity counts
        critical_issues = [f for f in findings if str(f.get("severity", "")).lower() == "critical"]
        high_issues = [f for f in findings if str(f.get("severity", "")).lower() == "high"]
        medium_issues = [f for f in findings if str(f.get("severity", "")).lower() == "medium"]
        low_issues = [f for f in findings if str(f.get("severity", "")).lower() in ("low", "style", "refactoring")]

        score = self._calculate_score(findings)
        verdict = self._determine_verdict(score)

        verdict_emoji, verdict_label = self._verdict_display(verdict)

        template = Template(self.REPORT_TEMPLATE)
        report = template.render(
            pr_number=consolidated_findings.get("pr_number", "N/A"),
            pr_title=consolidated_findings.get("title", "Unknown PR"),
            pr_author=consolidated_findings.get("author", "Unknown"),
            total_files=consolidated_findings.get("total_files_reviewed", 0),
            additions=consolidated_findings.get("total_additions", 0),
            deletions=consolidated_findings.get("total_deletions", 0),
            score=score,
            verdict=verdict,
            verdict_emoji=verdict_emoji,
            verdict_label=verdict_label,
            security_count=len(security_issues),
            logic_count=len(logic_issues),
            style_count=len(style_issues),
            doc_count=len(doc_issues),
            total_count=len(findings),
            critical_count=len(critical_issues),
            high_count=len(high_issues),
            medium_count=len(medium_issues),
            low_count=len(low_issues),
            critical_issues=critical_issues,
            high_issues=high_issues,
            security_issues=security_issues,
            logic_issues=logic_issues,
            style_issues=style_issues,
            doc_issues=doc_issues,
        )

        self.logger.info(f"Report generated. Score: {score}/100, Verdict: {verdict}")
        return report

    def _calculate_score(self, findings: List[Dict[str, Any]]) -> int:
        """Calculate PR quality score (0-100) with weighted penalties"""
        score = 100
        for finding in findings:
            severity = str(finding.get("severity", "low")).lower()
            penalty = self.QUALITY_SCORE_FORMULA.get(severity, -1)
            score += penalty  # Penalties are negative values
        return max(0, min(100, score))

    def _determine_verdict(self, score: int) -> str:
        """Determine verdict label from score"""
        if score >= 80:
            return "approve"
        elif score >= 50:
            return "request_changes"
        else:
            return "reject"

    def _verdict_display(self, verdict: str):
        """Return emoji and label for verdict"""
        mapping = {
            "approve": ("✅", "APPROVED — Ready to merge"),
            "request_changes": ("⚠️", "REQUEST CHANGES"),
            "reject": ("❌", "REJECT — Major issues"),
        }
        return mapping.get(verdict, ("⚠️", "REVIEW NEEDED"))


def create_report_generator(llm_client: LLMClient = None) -> ReportGeneratorAgent:
    """Factory function to create Report Generator"""
    return ReportGeneratorAgent(llm_client)
