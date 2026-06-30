"""
Ollama Service
==============
Manages all interaction with the local Ollama API.
Includes model detection, health check, and structured prompt inference.
Falls back gracefully if Ollama is not running.
"""
from __future__ import annotations

import json
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

PREFERRED_MODELS = getattr(settings, 'OLLAMA_PREFERRED_MODELS', [
    'qwen2.5:7b', 'qwen2.5:3b', 'llama3.1:8b', 'gemma3:latest', 'llama3:latest'
])
BASE_URL = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')


def is_ollama_running() -> bool:
    """Check if the Ollama server is reachable."""
    try:
        r = requests.get(f"{BASE_URL}/api/tags", timeout=3)
        return r.status_code == 200
    except (requests.ConnectionError, requests.Timeout):
        return False


def get_available_model() -> str | None:
    """
    Return the first preferred model that is installed locally.
    Returns None if Ollama is not running or no preferred model is installed.
    """
    try:
        r = requests.get(f"{BASE_URL}/api/tags", timeout=5)
        if r.status_code != 200:
            return None
        installed = [m['name'] for m in r.json().get('models', [])]
        for model in PREFERRED_MODELS:
            if any(model in name for name in installed):
                return next(name for name in installed if model in name)
        return None
    except Exception as exc:
        logger.warning(f"Ollama model detection failed: {exc}")
        return None


def get_installation_instructions() -> dict:
    """Return step-by-step Ollama installation guide for the frontend."""
    return {
        'status': 'ollama_not_available',
        'message': 'Ollama is not running or not installed.',
        'steps': [
            '1. Download Ollama from https://ollama.ai/download',
            '2. Install and run Ollama (it runs as a background service)',
            '3. Open a terminal and run: ollama pull qwen2.5:8b-instruct',
            '4. Wait for the model to download (~5GB)',
            '5. Restart this application — AI features will activate automatically',
        ],
        'fallback_note': (
            'Fallback mode is active: project ranking, bullet selection, '
            'and skill reordering still work using local NLP (no Ollama required).'
        )
    }


def generate(prompt: str, model: str | None = None, temperature: float = 0.3) -> str:
    """
    Send a prompt to Ollama and return the generated text.

    Args:
        prompt:      The full prompt string.
        model:       Model name (auto-detected if None).
        temperature: Low temperature (0.3) for factual, constrained output.

    Returns:
        Generated text string, or empty string on failure.
    """
    if model is None:
        model = get_available_model()
    if model is None:
        logger.warning("No Ollama model available. Returning empty string.")
        return ''

    try:
        payload = {
            'model': model,
            'prompt': prompt,
            'stream': False,
            'options': {
                'temperature': temperature,
                'top_p': 0.9,
                'num_predict': 512,
            }
        }
        r = requests.post(f"{BASE_URL}/api/generate", json=payload, timeout=120)
        r.raise_for_status()
        return r.json().get('response', '').strip()
    except Exception as exc:
        logger.error(f"Ollama generation failed: {exc}")
        return ''
