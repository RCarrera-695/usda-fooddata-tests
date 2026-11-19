"""Shared LLM call used by the two LLM components (not a diagram node).

Calls Gemma served locally by Ollama through its HTTP API, with temperature 0
and a fixed seed, and asks for a JSON reply.

Environment variables:
    MC_LLM      "stub" returns the caller's fixed reply without calling Ollama
                (used by tests and CI); anything else, or unset, calls Ollama.
    MC_MODEL    Ollama model tag (default: gemma3:4b).
    OLLAMA_HOST Ollama server address (default: http://localhost:11434).
"""
import json
import os
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemma3:4b"
DEFAULT_HOST = "http://localhost:11434"


def generate(prompt: str, stub_reply: str) -> str:
    """Send one prompt to Gemma and return the raw reply text.

    In stub mode the caller's `stub_reply` is returned instead.
    """
    if not isinstance(prompt, str):
        raise ValueError("prompt must be a string")
    if os.environ.get("MC_LLM", "").lower() == "stub":
        return stub_reply
    host = os.environ.get("OLLAMA_HOST", DEFAULT_HOST).rstrip("/")
    if not host.startswith("http"):
        host = "http://" + host
    model = os.environ.get("MC_MODEL", DEFAULT_MODEL)
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "seed": 0},
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{host}/api/generate", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8")).get("response", "")
    except (urllib.error.URLError, OSError) as error:
        raise RuntimeError(
            f"Could not reach Ollama at {host}. Start it with `ollama serve` and "
            f"download the model with `ollama pull {model}`."
        ) from error


def parse_json_object(text: str) -> dict:
    """Parse a model reply into a JSON object, tolerating text around it.

    Raises ValueError if no JSON object can be found.
    """
    if not isinstance(text, str):
        raise ValueError("model reply must be a string")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("model reply contains no JSON object") from None
        try:
            data = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            raise ValueError("model reply is not valid JSON") from None
    if not isinstance(data, dict):
        raise ValueError("model reply is not a JSON object")
    return data
