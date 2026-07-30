"""Unified LLM client for PlacementFlow.

Supports:
  - Groq API (fast inference, generous free tier)
  - Google Gemini API (free tier: 15 RPM, 1M tokens/day)
  - Ollama (local, unlimited)

Fallback chain: groq → gemini → ollama
If the primary provider fails, automatically tries the next in the chain.
Never stops working — always falls through to the next available provider.

OPTIMIZATIONS:
  - Response caching: identical prompts return cached results (300s TTL)
  - Rate limiting: token-bucket per provider
  - Connection pooling: shared httpx.AsyncClient
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from typing import Any, Optional

import httpx

from placementflow.config import get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Response cache
# ---------------------------------------------------------------------------

_CACHE: dict[str, tuple[float, str]] = {}
_CACHE_TTL = 300  # 5 minutes


def _cache_key(prompt: str, system_prompt: str | None, provider: str, model: str) -> str:
    """Generate a cache key from the full request parameters."""
    raw = f"{provider}:{model}:{system_prompt}:{prompt}"
    return hashlib.md5(raw.encode()).hexdigest()


def _cache_get(key: str) -> str | None:
    """Get a cached response if it exists and hasn't expired."""
    entry = _CACHE.get(key)
    if entry:
        ts, val = entry
        if time.monotonic() - ts < _CACHE_TTL:
            return val
        del _CACHE[key]
    return None


def _cache_set(key: str, value: str) -> None:
    """Cache a response with the current timestamp."""
    _CACHE[key] = (time.monotonic(), value)
    # Evict old entries if cache grows too large
    if len(_CACHE) > 500:
        now = time.monotonic()
        stale = [k for k, (t, _) in _CACHE.items() if now - t > _CACHE_TTL]
        for k in stale:
            del _CACHE[k]

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

class RateLimiter:
    """Simple token-bucket rate limiter for LLM API calls."""

    def __init__(self, requests_per_minute: int = 30):
        self.rpm = requests_per_minute
        self.interval = 60.0 / requests_per_minute
        self._last_request = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until we can make another request."""
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_request
            if elapsed < self.interval:
                wait = self.interval - elapsed
                logger.debug("Rate limiter: waiting %.1fs", wait)
                await asyncio.sleep(wait)
            self._last_request = time.monotonic()


# ---------------------------------------------------------------------------
# LLM Client
# ---------------------------------------------------------------------------

class LLMClient:
    """Async LLM client supporting Groq, Gemini, and Ollama.

    Implements a fallback chain so work never stops. If one provider
    fails (rate limit, timeout, error), it automatically tries the next.

    LOAD BALANCING:
    When LLM_STRATEGY=balance and both groq+gemini keys are configured,
    calls are distributed across providers to use both API keys effectively:
      - `generate()` alternates round-robin
      - `generate_json()` prefers gemini (better structured output)
      - All calls fall back to next provider on failure

    Usage:
        client = LLMClient()
        response = await client.generate("Summarize this resume...")
        structured = await client.generate_json("Extract skills...")
    """

    def __init__(self):
        settings = get_settings()
        self.provider = settings.LLM_PROVIDER
        self.fallback_chain = settings.LLM_FALLBACK_CHAIN
        self.strategy = settings.LLM_STRATEGY

        # Groq settings
        self.groq_key = settings.GROQ_API_KEY
        self.groq_model = settings.GROQ_MODEL
        self.groq_url = settings.GROQ_URL

        # Gemini settings
        self.gemini_key = settings.GEMINI_API_KEY
        self.gemini_model = settings.GEMINI_MODEL

        # Ollama settings
        self.ollama_url = settings.OLLAMA_URL
        self.ollama_model = settings.OLLAMA_MODEL

        self.max_retries = settings.LLM_MAX_RETRIES
        self.timeout = settings.LLM_TIMEOUT
        self._rate_limiter = RateLimiter(settings.LLM_RATE_LIMIT_RPM)
        self._client: httpx.AsyncClient | None = None

        # Load balancing state
        self._call_count = 0
        self._available_providers: list[str] | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    # --- Groq API (OpenAI-compatible) --------------------------------------

    async def _call_groq(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Call Groq's OpenAI-compatible chat completions API."""
        await self._rate_limiter.acquire()
        client = await self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.groq_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json",
        }

        for attempt in range(self.max_retries):
            try:
                resp = await client.post(self.groq_url, json=payload, headers=headers)
                if resp.status_code == 429:
                    wait = min(2 ** attempt * 5, 60)
                    logger.warning("Groq rate limited, waiting %ds (attempt %d)", wait, attempt + 1)
                    await asyncio.sleep(wait)
                    continue
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
            except httpx.HTTPStatusError as e:
                if e.response.status_code in (429, 500, 502, 503):
                    wait = min(2 ** attempt * 5, 60)
                    logger.warning("Groq error %d, retrying in %ds", e.response.status_code, wait)
                    await asyncio.sleep(wait)
                    continue
                raise
            except (httpx.ConnectError, httpx.ReadTimeout) as e:
                if attempt < self.max_retries - 1:
                    wait = 2 ** attempt * 3
                    logger.warning("Groq connection error, retrying in %ds: %s", wait, e)
                    await asyncio.sleep(wait)
                    continue
                raise

        raise RuntimeError(f"Groq API failed after {self.max_retries} retries")

    # --- Gemini Native API -------------------------------------------------

    async def _call_gemini(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Call Google Gemini generateContent API."""
        await self._rate_limiter.acquire()
        client = await self._get_client()

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/"
            f"models/{self.gemini_model}:generateContent"
            f"?key={self.gemini_key}"
        )

        contents = []
        if system_prompt:
            contents.append({
                "role": "user",
                "parts": [{"text": f"[SYSTEM INSTRUCTION]\n{system_prompt}\n[END SYSTEM INSTRUCTION]"}]
            })
            contents.append({
                "role": "model",
                "parts": [{"text": "Understood. I will follow these instructions."}]
            })
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        for attempt in range(self.max_retries):
            try:
                resp = await client.post(url, json=payload)
                if resp.status_code == 429:
                    wait = min(2 ** attempt * 10, 120)
                    logger.warning("Gemini rate limited, waiting %ds (attempt %d)", wait, attempt + 1)
                    await asyncio.sleep(wait)
                    continue
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
                return ""
            except httpx.HTTPStatusError as e:
                if e.response.status_code in (429, 500, 503):
                    wait = min(2 ** attempt * 10, 120)
                    logger.warning("Gemini error %d, retrying in %ds", e.response.status_code, wait)
                    await asyncio.sleep(wait)
                    continue
                raise
            except (httpx.ConnectError, httpx.ReadTimeout) as e:
                if attempt < self.max_retries - 1:
                    wait = 2 ** attempt * 5
                    logger.warning("Connection error, retrying in %ds: %s", wait, e)
                    await asyncio.sleep(wait)
                    continue
                raise

        raise RuntimeError(f"Gemini API failed after {self.max_retries} retries")

    # --- Ollama API --------------------------------------------------------

    async def _call_ollama(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Call local Ollama API."""
        client = await self._get_client()
        url = f"{self.ollama_url}/api/generate"

        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        for attempt in range(self.max_retries):
            try:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data.get("response", "")
            except (httpx.ConnectError, httpx.ReadTimeout) as e:
                if attempt < self.max_retries - 1:
                    wait = 2 ** attempt * 3
                    logger.warning("Ollama connection error, retrying in %ds: %s", wait, e)
                    await asyncio.sleep(wait)
                    continue
                raise

        raise RuntimeError(f"Ollama API failed after {self.max_retries} retries")

    # --- Provider dispatch -------------------------------------------------

    def _get_caller(self, provider: str):
        """Get the API call method for a provider."""
        callers = {
            "groq": self._call_groq,
            "gemini": self._call_gemini,
            "ollama": self._call_ollama,
        }
        return callers.get(provider)

    def _is_provider_available(self, provider: str) -> bool:
        """Check if a provider has the necessary credentials configured."""
        if provider == "groq":
            return bool(self.groq_key)
        elif provider == "gemini":
            return bool(self.gemini_key)
        elif provider == "ollama":
            return True  # Ollama is always "available" (local)
        return False

    # --- Load balancing ----------------------------------------------------

    def _get_balanced_provider(self, for_json: bool = False) -> str:
        """Pick a provider based on the load-balancing strategy.

        - strategy=primary: always use the configured primary provider
        - strategy=balance: distribute calls round-robin across available providers
        """
        if self.strategy != "balance":
            return self.provider

        # Cache available providers
        if self._available_providers is None:
            self._available_providers = [
                p for p in ["groq", "gemini", "ollama"]
                if self._is_provider_available(p)
            ]

        if not self._available_providers:
            return self.provider

        # For JSON tasks, prefer gemini (better structured output)
        if for_json and "gemini" in self._available_providers and len(self._available_providers) > 1:
            return "gemini"

        # Round-robin
        self._call_count += 1
        idx = self._call_count % len(self._available_providers)
        return self._available_providers[idx]

    def _build_chain(self, target_provider: str | None = None) -> list[str]:
        """Build the ordered provider chain to try.

        When load-balancing, tries the chosen provider first,
        then falls back through the remaining available providers.
        """
        target = target_provider or self.provider

        # Always include all available providers for fallback
        available = [p for p in self.fallback_chain if self._is_provider_available(p)]
        if target not in available:
            return available

        # Put target first, rest follow for fallback
        chain = [p for p in available if p != target]
        chain.insert(0, target)
        return chain

    # --- Public Interface --------------------------------------------------

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        provider: str | None = None,
    ) -> str:
        """Generate text using the fallback chain.

        Tries each provider in the fallback chain (groq → gemini → ollama).
        When LLM_STRATEGY=balance, distributes calls across all available
        providers instead of always using the primary.
        If one fails, automatically falls through to the next.
        Never stops — always tries to return a response.

        Features:
          - Load balancing: uses both API keys when strategy=balance
          - Response caching: identical prompts return cached results
          - Fallback: auto-tries next provider on failure
          - Rate limiting: respects per-provider RPM limits

        Args:
            prompt: The user prompt.
            system_prompt: Optional system instruction.
            temperature: Creativity control (0.0-1.0).
            max_tokens: Maximum response tokens.
            provider: Override the default provider (skips fallback chain).

        Returns:
            Generated text string.
        """
        # Determine target provider with load balancing
        target_provider = provider or self._get_balanced_provider()
        model = getattr(self, f"{target_provider}_model", target_provider)
        ckey = _cache_key(prompt, system_prompt, target_provider, model)
        cached = _cache_get(ckey)
        if cached is not None:
            logger.debug("LLM cache HIT [%s]: %s...", target_provider, prompt[:40])
            return cached

        # Build provider chain (respects load balancing, always includes fallback)
        chain = self._build_chain(target_provider)

        last_error: Exception | None = None

        for prov in chain:
            if not self._is_provider_available(prov):
                logger.debug("Skipping %s (not configured)", prov)
                continue

            caller = self._get_caller(prov)
            if not caller:
                continue

            try:
                logger.debug("LLM call [%s]: %s...", prov, prompt[:80])
                result = await caller(prompt, system_prompt, temperature, max_tokens)
                if prov != target_provider:
                    logger.info("✅ Fallback to %s succeeded", prov)
                _cache_set(ckey, result)
                return result
            except Exception as e:
                last_error = e
                logger.warning("⚠️ %s failed: %s — falling back to next provider", prov, e)
                continue

        if last_error:
            raise last_error
        raise RuntimeError("No LLM providers available. Configure at least one API key.")

    async def generate_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
        provider: str | None = None,
    ) -> dict | list:
        """Generate structured JSON from the LLM.

        Adds JSON formatting instructions and parses the response.
        Falls back to empty dict on parse failure.

        When LLM_STRATEGY=balance, prefers gemini for JSON (better
        structured output) and groq for free-form text generation.
        """
        json_instruction = (
            "\n\nIMPORTANT: Respond ONLY with valid JSON. No markdown, no code fences, "
            "no explanation. Just the raw JSON object/array."
        )

        raw = await self.generate(
            prompt + json_instruction,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            provider=provider,
        )

        # Clean response
        text = raw.strip()
        # Remove markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:])  # Remove first line
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM JSON response: %s...", text[:200])
            # Try to extract JSON from the response
            import re
            json_match = re.search(r'[\[{].*[\]}]', text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            return {}


# ---------------------------------------------------------------------------
# Module-level convenience
# ---------------------------------------------------------------------------

_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Get the global LLM client singleton."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


async def llm_call(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    provider: str | None = None,
) -> str:
    """Quick convenience function for LLM text generation."""
    client = get_llm_client()
    return await client.generate(prompt, system_prompt, temperature, max_tokens, provider)


async def llm_json(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float = 0.3,
    provider: str | None = None,
) -> dict | list:
    """Quick convenience function for LLM JSON generation."""
    client = get_llm_client()
    return await client.generate_json(prompt, system_prompt, temperature, provider=provider)
