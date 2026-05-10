import logging
from llm.client import LLMClient

logger = logging.getLogger(__name__)

class SecurityAgent:
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def scan(self, patch: str, filename: str):
        return []
