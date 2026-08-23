import asyncio
import logging
import time
from typing import Dict, List

logger = logging.getLogger("jarvis.security")

class ConfigurationError(Exception):
    """Exception raised when API keys configuration is invalid or empty."""
    pass

class APIKeyRotator:
    """
    Circular rotation manager for LLM API keys.
    Thread-safe / Coroutine-safe using asyncio.Lock.
    Supports blacklisting bad/unauthorized keys and temporary cooldowns for rate limits.
    """
    def __init__(self, keys: List[str], rate_limit_cooldown_seconds: int = 60):
        self.all_keys = [key.strip() for key in keys if key.strip()]
        self.invalid_keys = set()
        self.cooldowns: Dict[str, float] = {}
        self.rate_limit_cooldown_seconds = rate_limit_cooldown_seconds
        self._index = 0
        self._lock = asyncio.Lock()
        
        if not self.all_keys:
            raise ConfigurationError(
                "No API keys configured! Please set AI_API_KEYS or GROQ_API_KEY in your .env file."
            )

    def _active_keys(self) -> List[str]:
        now = time.monotonic()
        return [
            key for key in self.all_keys
            if key not in self.invalid_keys and self.cooldowns.get(key, 0) <= now
        ]

    async def get_next_key(self) -> str:
        """Get the next active API key and advance the circular pointer."""
        async with self._lock:
            active_keys = self._active_keys()
            if not active_keys:
                raise ConfigurationError("No configured API keys are currently available.")
            
            # Ensure index is within range of active keys
            self._index = self._index % len(active_keys)
            key = active_keys[self._index]
            self._index = (self._index + 1) % len(active_keys)
            return key

    async def get_current_key(self) -> str:
        """Backward-compatible alias for circular key retrieval."""
        return await self.get_next_key()

    async def rotate_key(self) -> str:
        """Move index to the next active key."""
        async with self._lock:
            active_keys = self._active_keys()
            if not active_keys:
                raise ConfigurationError("No configured API keys are currently available.")
            
            self._index = (self._index + 1) % len(active_keys)
            logger.info(f"AI provider key rotated to index #{self._index}")
            return active_keys[self._index]

    async def mark_key_invalid(self, key: str):
        """Mark a key as invalid (e.g. permanent authentication failure)."""
        async with self._lock:
            if key in self.all_keys and key not in self.invalid_keys:
                self.invalid_keys.add(key)
                logger.warning(f"API key at index #{self.all_keys.index(key)} marked as permanently invalid and removed from rotation.")

    async def mark_key_rate_limited(self, key: str, retry_after_seconds: int = None):
        """Put a rate-limited key on temporary cooldown so another key can be tried."""
        cooldown = retry_after_seconds or self.rate_limit_cooldown_seconds
        async with self._lock:
            if key in self.all_keys and key not in self.invalid_keys:
                self.cooldowns[key] = time.monotonic() + max(1, cooldown)
                logger.warning(f"API key at index #{self.all_keys.index(key)} rate-limited; cooling down for {cooldown}s.")
                
    async def get_active_keys_count(self) -> int:
        async with self._lock:
            return len(self._active_keys())

    async def get_total_keys_count(self) -> int:
        async with self._lock:
            return len(self.all_keys) - len(self.invalid_keys)
