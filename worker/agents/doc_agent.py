import logging
from llm.client import LLMClient

logger = logging.getLogger(__name__)

class DocumentationAgent:
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def audit(self, patch: str, filename: str):
        return []
