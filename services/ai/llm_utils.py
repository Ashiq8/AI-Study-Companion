"""
LLM Client Utility Module.
Handles provider selection, local Ollama calls, and Groq compatibility while enforcing JSON response parsing.
"""

import json
import re
from typing import Dict, Any

import requests
from groq import Groq
from config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    get_logger,
)

logger = get_logger(__name__)

_groq_client: Groq | None = None


def get_groq_client() -> Groq:
    """Returns singleton Groq API client instance."""
    global _groq_client
    if _groq_client is None:
        if not GROQ_API_KEY or GROQ_API_KEY.strip() == "your_groq_api_key_here":
            logger.warning("GROQ_API_KEY is not set or contains default placeholder!")
        _groq_client = Groq(api_key=GROQ_API_KEY)
    return _groq_client


def call_ollama_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """Calls a local Ollama server using the chat endpoint and parses JSON output."""
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "stream": False,
        "format": "json",
    }

    logger.info(f"Calling Ollama API (model={OLLAMA_MODEL}, temp={temperature})")

    try:
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()
        content = data.get("message", {}).get("content", "{}")
        cleaned = clean_json_response(content)
        parsed_data = json.loads(cleaned)
        return parsed_data
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Ollama JSON response: {str(e)}\nRaw Content: {content}")
        raise ValueError(f"Invalid JSON returned by Ollama model: {str(e)}") from e
    except Exception as e:
        logger.error(f"Ollama API call error: {str(e)}", exc_info=True)
        raise RuntimeError(f"Ollama API call failed: {str(e)}") from e


def clean_json_response(raw_text: str) -> str:
    """
    Cleans markdown code fences and extraneous whitespace from raw LLM output strings.

    Args:
        raw_text (str): Output string from LLM.

    Returns:
        str: Sanitized JSON string.
    """
    cleaned = raw_text.strip()
    # Remove markdown ```json ... ``` or ``` ... ``` wrappers
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
    return cleaned


def call_groq_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2
) -> Dict[str, Any]:
    """
    Calls the configured LLM provider with JSON response format enforced.

    Args:
        system_prompt (str): System instruction prompt.
        user_prompt (str): User prompt content.
        temperature (float): Sampling temperature. Default 0.2.

    Returns:
        Dict[str, Any]: Parsed JSON response dictionary.
    """
    provider = (LLM_PROVIDER or "ollama").lower()

    if provider == "ollama":
        return call_ollama_json(system_prompt, user_prompt, temperature=temperature)

    client = get_groq_client()
    logger.info(f"Calling Groq API (model={GROQ_MODEL}, temp={temperature})")

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content or "{}"
        cleaned = clean_json_response(content)
        parsed_data = json.loads(cleaned)
        return parsed_data

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM JSON response: {str(e)}\nRaw Content: {content}")
        raise ValueError(f"Invalid JSON returned by Groq model: {str(e)}") from e
    except Exception as e:
        logger.error(f"Groq API call error: {str(e)}", exc_info=True)
        raise RuntimeError(f"Groq API call failed: {str(e)}") from e
