import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

sys.setrecursionlimit(5000)

OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"
DEFAULT_OPENROUTER_MODEL = "meta-llama/llama-3.3-70b-instruct"
MODELS_CACHE_TTL_SECONDS = 300
_openrouter_models_cache = {"models": None, "fetched_at": 0.0}


def _default_provider():
    load_dotenv()
    provider = os.getenv("AI_PROVIDER", "").strip().lower()
    if not provider:
        if os.getenv("OPENROUTER_API_KEY"):
            provider = "openrouter"
        elif os.getenv("GROQ_API_KEY"):
            provider = "groq"
        else:
            provider = "openai"
    return provider


def _provider_config(provider=None, model=None):
    load_dotenv()
    selected_provider = (provider or "").strip().lower() or _default_provider()

    settings = {
        "openrouter": (
            os.getenv("OPENROUTER_API_KEY"),
            os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL).strip() or DEFAULT_OPENROUTER_MODEL,
            "https://openrouter.ai/api/v1",
        ),
        "groq": (
            os.getenv("GROQ_API_KEY"),
            os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b",
            "https://api.groq.com/openai/v1",
        ),
        "openai": (
            os.getenv("OPENAI_API_KEY"),
            os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            "https://api.openai.com/v1",
        ),
    }
    if selected_provider not in settings:
        raise RuntimeError(f"Unsupported AI_PROVIDER '{selected_provider}'. Use openrouter, groq, or openai.")
    api_key, default_model, base_url = settings[selected_provider]
    selected_model = (model or "").strip() or default_model
    if not api_key:
        raise RuntimeError(f"AI_PROVIDER={selected_provider} requires its API key")
    return selected_provider, api_key, selected_model, base_url


def get_provider_info():
    load_dotenv()
    provider = _default_provider()
    defaults = {
        "openrouter": os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL).strip() or DEFAULT_OPENROUTER_MODEL,
        "groq": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b",
        "openai": os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
    }
    return {
        "provider": provider,
        "default_model": defaults.get(provider, DEFAULT_OPENROUTER_MODEL),
        "openrouter_default_model": defaults["openrouter"],
        "configured_providers": {
            "openrouter": bool(os.getenv("OPENROUTER_API_KEY", "").strip()),
            "groq": bool(os.getenv("GROQ_API_KEY", "").strip()),
            "openai": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        },
    }


def _is_zero_price(value):
    if value is None or value == "":
        return False
    try:
        return float(value) == 0.0
    except (TypeError, ValueError):
        return False


def get_openrouter_models(free_only=False, force_refresh=False):
    load_dotenv()
    now = time.time()
    cached_models = _openrouter_models_cache["models"]
    if (
        not force_refresh
        and cached_models is not None
        and (now - _openrouter_models_cache["fetched_at"]) < MODELS_CACHE_TTL_SECONDS
    ):
        models = cached_models
    else:
        headers = {}
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(OPENROUTER_MODELS_URL, headers=headers, timeout=20)
        if not response.ok:
            raise RuntimeError(f"Failed to fetch OpenRouter models ({response.status_code}): {response.text[:300]}")

        raw_models = response.json().get("data", [])
        parsed = []
        for item in raw_models:
            model_id = (item.get("id") or "").strip()
            if not model_id:
                continue
            pricing = item.get("pricing") or {}
            prompt_price = pricing.get("prompt")
            completion_price = pricing.get("completion")
            is_free = model_id.endswith(":free") or (
                _is_zero_price(prompt_price) and _is_zero_price(completion_price)
            )
            parsed.append({
                "id": model_id,
                "name": (item.get("name") or model_id).strip(),
                "is_free": is_free,
                "context_length": item.get("context_length"),
                "prompt_price": prompt_price,
                "completion_price": completion_price,
            })

        parsed.sort(key=lambda m: (not m["is_free"], m["name"].lower(), m["id"].lower()))
        _openrouter_models_cache["models"] = parsed
        _openrouter_models_cache["fetched_at"] = now
        models = parsed

    if free_only:
        return [m for m in models if m["is_free"]]
    return models


def _call_llm(prompt, provider=None, model=None):
    selected_provider, api_key, selected_model, base_url = _provider_config(provider=provider, model=model)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if selected_provider == "openrouter":
        app_url = os.getenv("OPENROUTER_APP_URL", "").strip()
        if app_url:
            headers["HTTP-Referer"] = app_url
        headers["X-Title"] = os.getenv("OPENROUTER_APP_NAME", "AI Article Generator").strip() or "AI Article Generator"

    response = requests.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json={
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "1024")),
        },
        timeout=120,
    )
    if not response.ok:
        raise RuntimeError(f"{response.status_code}: {response.text[:500]}")
    data = response.json()
    content = data["choices"][0]["message"].get("content", "").strip()
    if not content:
        raise RuntimeError("The AI provider returned an empty response")
    return content


def generate_article(topic, progress_callback=None, provider=None, model=None):
    try:
        selected_provider, _, selected_model, _ = _provider_config(provider=provider, model=model)
        if progress_callback:
            progress_callback("Initializing", f"Preparing agents ({selected_provider}: {selected_model})...")
            progress_callback("Researcher", "Gathering information on the topic...")
        research = _call_llm(
            f"Research the topic '{topic}'. Provide accurate, useful notes and key facts for an article writer.",
            provider=selected_provider,
            model=selected_model,
        )

        if progress_callback:
            progress_callback("Creator", "Writing the article draft...")
        draft = _call_llm(
            f"Write a clear, well-structured Markdown article about '{topic}' using these research notes:\n\n{research}",
            provider=selected_provider,
            model=selected_model,
        )

        if progress_callback:
            progress_callback("Reviewer", "Reviewing and improving the article...")
        article = _call_llm(
            f"Review and improve this Markdown article about '{topic}'. Preserve useful detail, fix inaccuracies and grammar, and return only the final article.\n\n{draft}",
            provider=selected_provider,
            model=selected_model,
        )

        if progress_callback:
            progress_callback("Publisher", "Finalizing article...")
            progress_callback("Completed", "Article generation finished!")
        return {
            "status": "success",
            "article": article,
            "topic": topic,
            "provider": selected_provider,
            "model": selected_model,
        }
    except Exception as e:
        error_message = str(e).strip() or repr(e)
        if progress_callback:
            progress_callback("Error", f"Failed: {error_message}")
        return {"status": "error", "error": error_message}


def main():
    topic = input("Enter the topic for the article: ").strip()
    print(f"\nStarting article generation on: {topic}\n")
    result = generate_article(topic, progress_callback=lambda agent, status: print(f"{agent}: {status}"))
    if result["status"] == "success":
        Path("article.md").write_text(result["article"], encoding="utf-8")
        print("\nArticle generation completed successfully!")
    else:
        print(f"\nError: {result['error']}")


if __name__ == "__main__":
    main()
