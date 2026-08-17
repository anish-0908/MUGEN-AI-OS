import asyncio
import logging
from typing import List, Dict, Any
from groq import Groq
from backend.app.core.config import settings
from backend.app.core.security import APIKeyRotator, ConfigurationError

logger = logging.getLogger("jarvis.llm_service")

RATE_LIMIT_KEYWORDS = ["rate limit", "rate_limit", "too many requests", "quota", "429"]
MODEL_ERROR_KEYWORDS = ["model", "not found", "does not exist", "invalid model", "decommissioned"]

def _fallback_for_model(model: str) -> str:
    fallback_map = {
        settings.CODE_MODEL: settings.CODE_MODEL_FALLBACK,
        settings.VISION_MODEL: settings.VISION_MODEL_FALLBACK,
    }
    fallback = fallback_map.get(model, "")
    return fallback if fallback and fallback != model else ""

# Initialize singleton rotator
rotator = None
try:
    if settings.AI_API_KEYS:
        rotator = APIKeyRotator(settings.AI_API_KEYS)
    else:
        logger.warning("No API keys found in Settings. Rotator not initialized.")
except Exception as e:
    logger.error(f"Failed to initialize API key rotator: {e}")

async def execute_groq_completion(
    model: str, 
    messages: List[Dict[str, str]], 
    temperature: float = 0.2, 
    max_tokens: int = 300
) -> str:
    """
    Execute a Groq chat completion using the concurrency-safe key rotator.
    If a key fails, it rotates and retries with the next one.
    """
    global rotator
    if rotator is None:
        # Re-check settings in case env was set dynamically
        keys = settings.AI_API_KEYS
        if not keys:
            raise ConfigurationError("No API keys configured! Please set AI_API_KEYS or GROQ_API_KEY in your env.")
        rotator = APIKeyRotator(keys)

    # Try each configured key once per retry cycle. The rotator skips invalid
    # keys and keys cooling down after rate-limit responses.
    total_count = await rotator.get_total_keys_count()
    if total_count == 0:
        raise ConfigurationError("All configured API keys have failed or been marked invalid.")

    model_candidates = [model]
    fallback_model = _fallback_for_model(model)
    if fallback_model:
        model_candidates.append(fallback_model)

    max_attempts = max(total_count, total_count * settings.MAX_RETRIES)
    last_error = None
    for selected_model in model_candidates:
        for attempt in range(max_attempts):
            api_key = await rotator.get_next_key()
            try:
                client = Groq(api_key=api_key)
                loop = asyncio.get_running_loop()

                def sync_call():
                    return client.chat.completions.create(
                        model=selected_model,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )

                completion = await loop.run_in_executor(None, sync_call)
                return completion.choices[0].message.content
            except Exception as e:
                last_error = e
                err_msg = str(e).lower()
                logger.warning(f"Groq API call failed (attempt {attempt+1}/{max_attempts}): {e}")

                # Check if this is a permanent authentication error
                is_auth_error = any(kw in err_msg for kw in ["unauthorized", "invalid_api_key", "api key is invalid", "forbidden", "authentication", "401", "403"])
                is_rate_limit = any(kw in err_msg for kw in RATE_LIMIT_KEYWORDS)
                if is_auth_error:
                    await rotator.mark_key_invalid(api_key)
                elif is_rate_limit:
                    retry_after = getattr(getattr(e, "response", None), "headers", {}).get("retry-after")
                    try:
                        retry_after_seconds = int(float(retry_after)) if retry_after else None
                    except (TypeError, ValueError):
                        retry_after_seconds = None
                    await rotator.mark_key_rate_limited(api_key, retry_after_seconds)

                # If it's a permanent error and it was the only key, raise it immediately
                if is_auth_error and total_count == 1:
                    raise e

                is_model_error = "model" in err_msg and any(kw in err_msg for kw in MODEL_ERROR_KEYWORDS)
                if is_model_error and selected_model != model_candidates[-1]:
                    logger.warning(f"Model {selected_model} failed; trying fallback model {model_candidates[-1]}.")
                    break
            
    raise Exception(f"All configured API keys failed to complete the request: {last_error}")
