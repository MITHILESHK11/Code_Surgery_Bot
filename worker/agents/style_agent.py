import logging
from llm.client import LLMClient

logger = logging.getLogger(__name__)

class StyleAgent:
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def review(self, patch: str, filename: str):
        return []
