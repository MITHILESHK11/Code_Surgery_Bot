import asyncio
import httpx
import logging
from backend.core.config import settings

logger = logging.getLogger(__name__)

class LLMClient:
    """
    Production-grade LLM client with multi-backend support.
    Order of preference: AMD (MI300X) -> Gemini -> Hugging Face (Fallback)
    """

    def __init__(self):
        self.amd_url = getattr(settings, "AMD_VLLM_ENDPOINT", None)
        self.gemini_key = getattr(settings, "GEMINI_API_KEY", None)
        self.hf_token = getattr(settings, "HF_TOKEN", None)

    async def complete(self, system: str, user: str, temperature: float = 0.1) -> str:
        """Execute completion with automatic fallback logic."""
        
        # 1. Try AMD MI300X (High performance)
        if self.amd_url and self.amd_url != "http://YOUR_AMD_INSTANCE_IP:8000":
            try:
                return await self._call_vllm(self.amd_url, system, user)
            except Exception as e:
                logger.warning(f"AMD Backend failed: {e}. Falling back to Gemini.")

        # 2. Try Google Gemini (Reliable & Fast)
        if self.gemini_key and self.gemini_key != "YOUR_GEMINI_API_KEY_HERE":
            try:
                return await self._call_gemini(system, user)
            except Exception as e:
                logger.warning(f"Gemini Backend failed: {e}. Falling back to Hugging Face.")

        # 3. Try Hugging Face (Robust fallback)
        if self.hf_token:
            try:
                return await self._call_huggingface(system, user)
            except Exception as e:
                logger.error(f"Hugging Face Backend also failed: {e}")
        
        raise RuntimeError("All LLM backends failed. Please check API keys.")

    async def _call_vllm(self, url, system, user):
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{url}/v1/chat/completions",
                json={
                    "model": "deepseek-ai/deepseek-coder-33b-instruct",
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]
                }
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    async def _call_gemini(self, system, user):
        # Implementation for Google Gemini Flash
        import google.generativeai as genai
        genai.configure(api_key=self.gemini_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = await asyncio.to_thread(model.generate_content, f"{system}\n\n{user}")
        return response.text

    async def _call_huggingface(self, system, user):
        """Hugging Face Inference API Fallback."""
        API_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"
        headers = {"Authorization": f"Bearer {self.hf_token}"}
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                API_URL,
                headers=headers,
                json={"inputs": f"<s>[INST] {system}\n{user} [/INST]"}
            )
            resp.raise_for_status()
            return resp.json()[0]["generated_text"]
