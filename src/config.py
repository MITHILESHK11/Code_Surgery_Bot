"""Configuration module for Code Surgery Bot"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# GitHub Configuration
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("GITHUB_TOKEN environment variable is required")

# LLM Configuration
MODEL_ENDPOINT = os.getenv("MODEL_ENDPOINT")
MODEL_NAME = os.getenv("MODEL_NAME", "deepseek-ai/deepseek-coder-33b-instruct")
SECONDARY_MODEL = os.getenv("SECONDARY_MODEL", "meta-llama/Llama-2-70b-chat-hf")
ROUTER_MODEL = os.getenv("ROUTER_MODEL", "mistralai/Mistral-7B-Instruct-v0.1")

# HuggingFace Configuration
HF_TOKEN = os.getenv("HF_TOKEN")

# Application Settings
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
TIMEOUT = int(os.getenv("TIMEOUT", "300"))
PORT = int(os.getenv("PORT", "8000"))
GRADIO_PORT = int(os.getenv("GRADIO_PORT", "7860"))

# Feature Flags
ENABLE_PARALLEL_AGENTS = os.getenv("ENABLE_PARALLEL_AGENTS", "true").lower() == "true"
ENABLE_GITHUB_POSTING = os.getenv("ENABLE_GITHUB_POSTING", "false").lower() == "true"
ENABLE_CACHING = os.getenv("ENABLE_CACHING", "true").lower() == "true"

# Agent Settings
LOGIC_CHECKER_TEMPERATURE = float(os.getenv("LOGIC_CHECKER_TEMP", "0.5"))
SECURITY_AGENT_TEMPERATURE = float(os.getenv("SECURITY_AGENT_TEMP", "0.3"))
STYLE_AGENT_TEMPERATURE = float(os.getenv("STYLE_AGENT_TEMP", "0.5"))
REPORT_TEMPERATURE = float(os.getenv("REPORT_TEMP", "0.7"))

# Scoring Configuration
CRITICAL_PENALTY = int(os.getenv("CRITICAL_PENALTY", "20"))
HIGH_PENALTY = int(os.getenv("HIGH_PENALTY", "10"))
MEDIUM_PENALTY = int(os.getenv("MEDIUM_PENALTY", "5"))
LOW_PENALTY = int(os.getenv("LOW_PENALTY", "2"))

# Verdict Thresholds
APPROVE_SCORE_THRESHOLD = int(os.getenv("APPROVE_THRESHOLD", "80"))
REQUEST_CHANGES_THRESHOLD = int(os.getenv("REQUEST_THRESHOLD", "50"))
