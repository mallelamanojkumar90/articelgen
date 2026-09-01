import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

sys.setrecursionlimit(5000)


def _provider_config():
    load_dotenv()
    provider = os.getenv("AI_PROVIDER", "").strip().lower()
    if not provider:
        provider = "groq" if os.getenv("GROQ_API_KEY") else "openrouter" if os.getenv("OPENROUTER_API_KEY") else "openai"

    settings = {
        "groq": (os.getenv("GROQ_API_KEY"), os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), "https://api.groq.com/openai/v1"),
        "openrouter": (os.getenv("OPENROUTER_API_KEY"), os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct"), "https://openrouter.ai/api/v1"),
        "openai": (os.getenv("OPENAI_API_KEY"), os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "https://api.openai.com/v1"),
    }
    if provider not in settings:
        raise RuntimeError(f"Unsupported AI_PROVIDER '{provider}'. Use groq, openrouter, or openai.")
    api_key, model, base_url = settings[provider]
    if not api_key:
        raise RuntimeError(f"AI_PROVIDER={provider} requires its API key")
    return api_key, model, base_url


def _call_llm(prompt):
    api_key, model, base_url = _provider_config()
    response = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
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


def generate_article(topic, progress_callback=None):
    try:
        if progress_callback:
            progress_callback("Initializing", "Preparing agents...")
            progress_callback("Researcher", "Gathering information on the topic...")
        research = _call_llm(
            f"Research the topic '{topic}'. Provide accurate, useful notes and key facts for an article writer."
        )

        if progress_callback:
            progress_callback("Creator", "Writing the article draft...")
        draft = _call_llm(
            f"Write a clear, well-structured Markdown article about '{topic}' using these research notes:\n\n{research}"
        )

        if progress_callback:
            progress_callback("Reviewer", "Reviewing and improving the article...")
        article = _call_llm(
            f"Review and improve this Markdown article about '{topic}'. Preserve useful detail, fix inaccuracies and grammar, and return only the final article.\n\n{draft}"
        )

        if progress_callback:
            progress_callback("Publisher", "Finalizing article...")
            progress_callback("Completed", "Article generation finished!")
        return {"status": "success", "article": article, "topic": topic}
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
