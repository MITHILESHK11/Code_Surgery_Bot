from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="code-surgery-bot",
    version="0.1.0",
    author="AMD Hackathon Team",
    author_email="team@codesurgerybot.dev",
    description="Autonomous multi-agent AI system for GitHub PR code reviews",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/code-surgery-bot",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Quality Assurance",
    ],
    python_requires=">=3.10",
    install_requires=[
        "crewai>=0.28.0",
        "langchain>=0.1.0",
        "PyGithub>=1.59.0",
        "gradio>=4.0.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.24.0",
        "vllm>=0.3.0",
        "huggingface_hub>=0.20.0",
        "python-dotenv>=1.0.0",
        "tree-sitter>=0.20.0",
    ],
)
