# Code Surgery Bot — Architecture Guide

## System Overview

```
┌─────────────────────────────────────────────────────┐
│           Gradio UI / FastAPI Backend                │
├─────────────────────────────────────────────────────┤
│                                                       │
│  ┌──────────────────────────────────────────────┐   │
│  │        User Input: GitHub PR URL              │   │
│  └──────────────┬───────────────────────────────┘   │
│                 │                                    │
│  ┌──────────────▼───────────────────────────────┐   │
│  │      PR Analyzer Agent (GitHub API)           │   │
│  │  • Fetches PR files, diffs, metadata         │   │
│  │  • Parses AST for supported languages        │   │
│  │  Returns: Structured PR data                 │   │
│  └──────────────┬───────────────────────────────┘   │
│                 │                                    │
│  ┌──────────────▼───────────────────────────────┐   │
│  │      Coordinator Agent                        │   │
│  │  • Decides which agents to run               │   │
│  │  • Dispatches tasks in parallel              │   │
│  │  • Resolves agent conflicts                  │   │
│  └──────┬────────────┬────────────┬──────────────┘   │
│         │            │            │                  │
│  ┌──────▼─┐  ┌──────▼─┐  ┌──────▼──┐  ┌──────────┐ │
│  │ Logic  │  │Security│  │ Style   │  │Documentation
│  │Checker │  │ Agent  │  │ Agent   │  │ Agent    │
│  │ Agent  │  │        │  │         │  │          │
│  └──────┬─┘  └──────┬─┘  └──────┬──┘  └──────┬───┘ │
│         │          │           │            │     │
│  ┌──────▼──────────▼───────────▼────────────▼───┐  │
│  │         Report Generator Agent                │  │
│  │  • Consolidates all findings                 │  │
│  │  • Calculates quality score                  │  │
│  │  • Generates Markdown report                 │  │
│  │  • Determines verdict (Approve/Changes/Reject)
│  └──────┬──────────────────────────────────────┘  │
│         │                                         │
│  ┌──────▼──────────────────────────────────────┐  │
│  │   Output: Markdown Review Report              │  │
│  │   ✅ Approve / ⚠️ Request Changes / ❌ Reject   │  │
│  └──────────────────────────────────────────────┘  │
│                                                    │
└─────────────────────────────────────────────────────┘
```

## Data Flow

### 1. PR Analyzer Phase
```
Input: https://github.com/owner/repo/pull/123

↓

GitHub API Call (PyGithub)
├─ Fetch PR metadata (title, description, author, etc.)
├─ Get all changed files and unified diffs
├─ Extract commit history
└─ Parse AST for Python/TS/Go files

↓

Output: PR Data JSON
{
  "pr_number": 123,
  "title": "Add feature X",
  "files": [
    {
      "filename": "src/feature.py",
      "status": "modified",
      "patch": "@@ -1,3 +1,5 @@...",
      "language": "python",
      "ast_info": {...}
    }
  ]
}
```

### 2. Coordinator Phase
```
Input: Structured PR data

↓

Coordinator decides:
├─ Which agents are relevant (skip Doc agent for .yaml)
├─ How to split work (file ranges per agent)
└─ Execution strategy (parallel > sequential)

↓

Dispatch tasks to agents:
├─ Logic Checker  → analyze code correctness
├─ Security Agent → scan for vulnerabilities
├─ Style Agent    → check code quality
└─ (optional) Doc Agent → audit documentation

↓

Wait for all agents to complete (parallel execution)
```

### 3. Agent Execution Phase

#### Logic Checker
```
Input: Code patch + filename
↓
LLM Analysis (DeepSeek-Coder-33B)
├─ Detect null pointers
├─ Check error handling
├─ Find edge cases
└─ Identify unreachable code
↓
Output: JSON array of logic issues
[
  {
    "line": 42,
    "severity": "HIGH",
    "title": "Missing null check",
    "description": "Variable 'user' could be None",
    "fix": "if user is not None: ..."
  }
]
```

#### Security Agent
```
Input: Code patch + filename
↓
LLM Analysis (Llama-2-70B-Chat)
├─ Check for SQL injection
├─ Find hardcoded secrets
├─ Detect XSS vulnerabilities
├─ Scan for insecure crypto
└─ Verify authentication
↓
Output: JSON array of security vulnerabilities
[
  {
    "line": 15,
    "severity": "CRITICAL",
    "title": "Hardcoded API key",
    "cvss": 9.0,
    "description": "API key exposed in source code",
    "fix": "Use os.getenv('API_KEY')"
  }
]
```

#### Style Agent
```
Input: Code patch + filename
↓
LLM Analysis (Mistral-7B-Instruct)
├─ Check naming conventions
├─ Detect code duplication
├─ Identify magic numbers
├─ Flag complex functions
└─ Review imports
↓
Output: JSON array of style suggestions
[
  {
    "line": 30,
    "type": "complexity",
    "severity": "medium",
    "description": "Function too long (85 lines)",
    "before": "def process_user_data(...):",
    "after": "def process_user_data(...):\n    # Split into smaller functions"
  }
]
```

### 4. Report Generation Phase
```
Input: Consolidated findings from Coordinator

↓

Report Generator:
├─ Deduplicates findings (same issue from multiple agents)
├─ Groups by severity (Critical → High → Medium → Low)
├─ Sorts by file and line number
├─ Calculates quality score (100 - penalties)
├─ Determines verdict based on score
│  ├─ 80-100: Approve
│  ├─ 50-79: Request Changes
│  └─ <50: Reject
└─ Renders Markdown template

↓

Output: GitHub-compatible Markdown Report
```

## Agent Communication

### Message Format
Each agent uses JSON for structured communication:

```json
{
  "issues": [
    {
      "filename": "src/auth.py",
      "line": 34,
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "title": "Issue title",
      "description": "Detailed explanation",
      "fix": "Suggested code fix",
      "cvss": 9.0
    }
  ]
}
```

### Conflict Resolution
When agents disagree (e.g., Logic suggests refactor that Security says breaks auth):

1. Coordinator identifies conflict (same line, different agents)
2. Coordinator prompts Mistral-7B: "Resolve conflict between..."
3. Final verdict merged into consolidated findings

## LLM Model Selection

| Task | Model | Why |
|------|-------|-----|
| **Logic Analysis** | DeepSeek-Coder-33B | Code-specialized, better at finding bugs |
| **Security Scanning** | Llama-2-70B-Chat | Largest, best for security knowledge |
| **Style Review** | Mistral-7B-Instruct | Fast, good at style tasks |
| **Report Writing** | Llama-2-70B-Chat | Natural language quality |
| **Routing** | Mistral-7B | Fast decisions |

## Performance Optimizations

### Parallel Execution
- All agents run simultaneously on different files
- Uses ThreadPoolExecutor for concurrent processing
- Significant speedup: 3-4x faster than sequential

### Batching
- Groups small files together
- Reduces LLM API calls
- Better inference efficiency

### Caching
- Cache PR fetches (GitHub rate limits)
- Cache AST parses (expensive operation)
- Cache LLM responses for identical code

## Error Handling

```
PR Fetch Error
  ├─ GitHub API unreachable → Retry with backoff
  ├─ PR doesn't exist → Return 404
  └─ Rate limited → Queue for later

LLM Error
  ├─ Timeout → Use cached response or skip agent
  ├─ Invalid JSON → Parse with regex, re-query
  └─ Server error → Fallback to HuggingFace API

Code Parse Error
  ├─ Syntax error → Note in report, continue
  ├─ Unsupported language → Mark as unknown
  └─ Binary file → Skip
```

## Extensibility

### Adding New Agents
1. Create new agent class inheriting base Agent
2. Implement `check()` or `scan()` method
3. Return JSON-formatted findings
4. Add to Coordinator dispatch logic

### Adding New Languages
1. Install tree-sitter-{language}
2. Add language detection in PR Analyzer
3. Add AST parsing for new language
4. Update agent prompts if needed

### Custom LLM Backends
1. Create new LLMClient subclass
2. Implement `generate()` and `generate_json()`
3. Pass to agents in initialization
