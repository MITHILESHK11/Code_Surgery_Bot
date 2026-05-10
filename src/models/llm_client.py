"""LLM Client - Production-grade inference client with Gemini + HuggingFace fallback"""

import os
import re
import json
import logging
import time
from typing import Optional, Dict, Any, List, Union

logger = logging.getLogger(__name__)


class LLMClient:
    """
    Production LLM client supporting:
    1. Google Gemini API (primary - fast, free tier available)
    2. HuggingFace Inference API (fallback)
    3. Local vLLM endpoint (AMD GPU mode)
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        backend: Optional[str] = None,
    ):
        self.logger = logging.getLogger(__name__)
        self.model_name = model_name
        self.endpoint = endpoint or os.getenv("MODEL_ENDPOINT")
        self.api_key = api_key
        self.client = None
        self.backend = backend or self._detect_backend()
        self._init_client()

    def _detect_backend(self) -> str:
        """Auto-detect best available backend"""
        if self.endpoint:
            return "vllm"
        if os.getenv("GEMINI_API_KEY"):
            return "gemini"
        if os.getenv("HF_TOKEN"):
            return "huggingface"
        # Default to gemini and let it fail gracefully
        return "gemini"

    def _init_client(self):
        """Initialize the appropriate client"""
        try:
            if self.backend == "gemini":
                self._init_gemini()
            elif self.backend == "vllm":
                self._init_vllm()
            elif self.backend == "huggingface":
                self._init_huggingface()
            self.logger.info(f"LLM client initialized with backend: {self.backend}")
        except Exception as e:
            self.logger.error(f"Failed to initialize {self.backend}: {e}")
            # Try fallback
            if self.backend != "gemini" and os.getenv("GEMINI_API_KEY"):
                self.logger.info("Falling back to Gemini API")
                self.backend = "gemini"
                self._init_gemini()

    def _init_gemini(self):
        """Initialize Google Gemini client"""
        try:
            import google.generativeai as genai
            key = self.api_key or os.getenv("GEMINI_API_KEY")
            if not key:
                raise ValueError("GEMINI_API_KEY not set")
            genai.configure(api_key=key)
            self.model_name = self.model_name or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
            self.client = genai.GenerativeModel(self.model_name)
            self.logger.info(f"Gemini client ready: {self.model_name}")
        except ImportError:
            raise ImportError("Install google-generativeai: pip install google-generativeai")

    def _init_vllm(self):
        """Initialize vLLM/OpenAI-compatible endpoint"""
        try:
            import openai
            self.model_name = self.model_name or os.getenv(
                "MODEL_NAME", "deepseek-ai/deepseek-coder-33b-instruct"
            )
            self.client = openai.OpenAI(
                api_key=os.getenv("AMD_API_KEY", "not-needed"),
                base_url=self.endpoint,
            )
            self.logger.info(f"vLLM client ready: {self.endpoint}")
        except ImportError:
            raise ImportError("Install openai: pip install openai")

    def _init_huggingface(self):
        """Initialize HuggingFace Inference API"""
        try:
            import openai
            self.model_name = self.model_name or os.getenv(
                "MODEL_NAME", "meta-llama/Meta-Llama-3-8B-Instruct"
            )
            self.client = openai.OpenAI(
                api_key=os.getenv("HF_TOKEN"),
                base_url="https://api-inference.huggingface.co/v1/",
            )
            self.logger.info(f"HuggingFace client ready: {self.model_name}")
        except ImportError:
            raise ImportError("Install openai: pip install openai")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        top_p: float = 0.95,
        retries: int = 3,
    ) -> str:
        """
        Generate text using the configured LLM backend.

        Args:
            prompt: User prompt
            system_prompt: System/role prompt
            temperature: Sampling temperature (0.0 - 1.0)
            max_tokens: Max tokens to generate
            top_p: Nucleus sampling parameter
            retries: Number of retry attempts on failure

        Returns:
            Generated text string
        """
        for attempt in range(retries):
            try:
                if self.backend == "gemini":
                    return self._generate_gemini(prompt, system_prompt, temperature, max_tokens)
                elif self.backend in ("vllm", "huggingface"):
                    return self._generate_openai(prompt, system_prompt, temperature, max_tokens, top_p)
                else:
                    raise ValueError(f"Unknown backend: {self.backend}")

            except Exception as e:
                self.logger.warning(f"Generation attempt {attempt + 1} failed: {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    raise

    def _generate_gemini(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Generate using Gemini API"""
        import google.generativeai as genai

        # Combine system prompt and user prompt for Gemini
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n---\n\n{prompt}"

        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        response = self.client.generate_content(
            full_prompt,
            generation_config=generation_config,
        )

        return response.text

    def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
        top_p: float,
    ) -> str:
        """Generate using OpenAI-compatible API (vLLM or HuggingFace)"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
        )
        return response.choices[0].message.content

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> Union[List, Dict]:
        """
        Generate and parse a JSON response from the LLM.

        Returns:
            Parsed JSON (list or dict), or empty list on failure
        """
        # Add explicit JSON instruction
        json_prompt = (
            f"{prompt}\n\n"
            "IMPORTANT: Respond with ONLY valid JSON. No markdown, no explanation. "
            "Start directly with [ or { character."
        )

        raw = self.generate(
            prompt=json_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return self._parse_json_response(raw)

    def _parse_json_response(self, raw: str) -> Union[List, Dict]:
        """Robust JSON extraction from LLM response"""
        if not raw:
            return []

        # Strip markdown code fences
        raw = re.sub(r"```(?:json)?\s*", "", raw)
        raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE)
        raw = raw.strip()

        # Try direct parse first
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Try extracting JSON array first (most common from agents)
        array_match = re.search(r"\[.*\]", raw, re.DOTALL)
        if array_match:
            try:
                return json.loads(array_match.group())
            except json.JSONDecodeError:
                pass

        # Try extracting JSON object
        obj_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if obj_match:
            try:
                result = json.loads(obj_match.group())
                # If it's a dict with a list value, return the list
                for key in ("issues", "vulnerabilities", "suggestions", "findings", "results"):
                    if key in result and isinstance(result[key], list):
                        return result[key]
                return result
            except json.JSONDecodeError:
                pass

        self.logger.warning(f"Could not parse JSON from response (len={len(raw)}). Raw snippet: {raw[:200]}")
        return []

    def batch_generate(
        self,
        prompts: List[str],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> List[str]:
        """Generate responses for a list of prompts"""
        results = []
        for i, prompt in enumerate(prompts):
            try:
                result = self.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                results.append(result)
                self.logger.debug(f"Batch generation {i+1}/{len(prompts)} done")
            except Exception as e:
                self.logger.error(f"Batch generation error for prompt {i}: {e}")
                results.append("")
        return results
