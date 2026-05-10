# Contributing to Code Surgery Bot

We welcome contributions from the community! This document outlines how to contribute.

## How to Contribute

### 1. Fork the Repository
```bash
# Go to https://github.com/your-org/code-surgery-bot
# Click "Fork" button
```

### 2. Clone Your Fork
```bash
git clone https://github.com/your-username/code-surgery-bot.git
cd code-surgery-bot
```

### 3. Create a Feature Branch
```bash
git checkout -b feature/your-feature-name
# Use descriptive names:
# feature/add-java-support
# fix/sql-injection-in-security-agent
# docs/add-deployment-guide
```

### 4. Make Your Changes
```bash
# Edit files, add tests, update docs
```

### 5. Commit with Clear Messages
```bash
git commit -m "feat: Add Java AST parsing support"
# Use conventional commits:
# feat: New feature
# fix: Bug fix
# docs: Documentation
# test: Add tests
# refactor: Code refactoring
```

### 6. Push to Your Fork
```bash
git push origin feature/your-feature-name
```

### 7. Open a Pull Request
```
# Go to original repo
# Click "New Pull Request"
# Select your branch
# Fill in PR description with:
# - What changes were made
# - Why they were needed
# - Any testing done
```

## Areas We Need Help

### 🌐 Language Support
- [ ] Add Java AST parsing (tree-sitter-java)
- [ ] Add Go AST parsing support
- [ ] Add Rust AST parsing support
- [ ] Add C++ AST parsing support
- [ ] Add C# AST parsing support

### 🔒 Security Improvements
- [ ] Enhanced OWASP Top 10 detection
- [ ] CVE database integration
- [ ] Dependency scanning (npm, Maven, pip)
- [ ] SBOM (Software Bill of Materials) generation
- [ ] License compliance checking

### 🧪 Testing
- [ ] Unit tests for all agents
- [ ] Integration tests for full workflow
- [ ] Mock GitHub API for testing
- [ ] Performance benchmarks
- [ ] Stress testing on large PRs (1000+ files)

### 📚 Documentation
- [ ] Agent system prompts guide
- [ ] API documentation
- [ ] Deployment guides (Docker, Kubernetes)
- [ ] Video tutorials
- [ ] FAQ section

### 🚀 Performance
- [ ] Optimize LLM inference speed
- [ ] Add caching layer
- [ ] Parallel processing improvements
- [ ] Memory optimization
- [ ] Cost reduction strategies

### 🎨 UI/UX
- [ ] Improve Gradio interface
- [ ] Add dark mode
- [ ] Better visualization of findings
- [ ] Export to PDF/HTML
- [ ] Real-time update streaming

## Development Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e .
pip install -r requirements.txt
pip install pytest pytest-cov

# Copy env template
cp .env.example .env
# Edit .env with your credentials
```

## Testing

```bash
# Run all tests
pytest tests/

# Run specific test
pytest tests/test_agents.py::TestLogicChecker

# Run with coverage
pytest --cov=src tests/

# View coverage report
coverage report
```

## Code Style

We follow PEP 8 guidelines:

```bash
# Format code with black
pip install black
black src/ app/

# Check linting with flake8
pip install flake8
flake8 src/ app/

# Check type hints with mypy
pip install mypy
mypy src/ app/
```

## Pull Request Guidelines

- **Small PRs are better:** Easier to review, faster to merge
- **One feature per PR:** Don't mix concerns
- **Add tests:** All new features should have tests
- **Update docs:** Keep README and docs in sync
- **Clear commit history:** Each commit should be logical and buildable

## Code Review Process

1. Someone reviews your PR (usually within 48 hours)
2. Reviewer may request changes
3. You make updates and push
4. Once approved, PR gets merged

## Questions?

- 💬 Open an issue for questions
- 📧 Email: team@codesurgerybot.dev
- 🐦 Twitter: [@CodeSurgeryBot](https://twitter.com)

---

Thank you for contributing to Code Surgery Bot! 🚀
