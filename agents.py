import os

from crewai import Agent


def get_llm():
    """Build the configured LLM for all article agents."""
    from crewai import LLM

    max_tokens = int(os.getenv("LLM_MAX_TOKENS", "2048"))
    provider = os.getenv("AI_PROVIDER", "").strip().lower()
    groq_key = os.getenv("GROQ_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    if not provider:
        provider = "groq" if groq_key else "openrouter" if openrouter_key else "openai"

    if provider == "groq":
        if not groq_key:
            raise RuntimeError("AI_PROVIDER=groq requires GROQ_API_KEY")
        model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        return LLM(
            model=f"groq/{model}",
            api_key=groq_key,
            base_url="https://api.groq.com/openai/v1",
            max_tokens=max_tokens,
        )

    if provider == "openrouter":
        if not openrouter_key:
            raise RuntimeError("AI_PROVIDER=openrouter requires OPENROUTER_API_KEY")
        model = os.getenv(
            "OPENROUTER_MODEL",
            "meta-llama/llama-3.3-70b-instruct",
        )
        return LLM(
            model=f"openrouter/{model}",
            api_key=openrouter_key,
            base_url="https://openrouter.ai/api/v1",
            max_tokens=max_tokens,
        )

    if provider == "openai":
        if not openai_key:
            raise RuntimeError("AI_PROVIDER=openai requires OPENAI_API_KEY")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return LLM(model=model, api_key=openai_key, max_tokens=max_tokens)

    raise RuntimeError(
        f"Unsupported AI_PROVIDER '{provider}'. Use groq, openrouter, or openai."
    )

# Researcher Agent: Gathers information on a topic
def create_researcher():
    return Agent(
        name="Researcher",
        role="Researches the given topic and provides a summary.",
        goal="Find and summarize relevant information.",
        backstory="You are an expert researcher skilled at gathering and summarizing information on any topic.",
        allow_delegation=False,
        max_iter=5,
        llm=get_llm(),
    )

# Creator Agent: Writes an article based on research
def create_creator():
    return Agent(
        name="Creator",
        role="Creates an article from research notes.",
        goal="Write a clear, informative article.",
        backstory="You are a talented writer who can turn research into engaging articles.",
        allow_delegation=False,
        max_iter=5,
        llm=get_llm(),
    )

# Reviewer Agent: Reviews and edits the article
def create_reviewer():
    return Agent(
        name="Reviewer",
        role="Reviews and edits the article for quality.",
        goal="Ensure the article is accurate and well-written.",
        backstory="You are a meticulous editor who ensures clarity, accuracy, and quality.",
        allow_delegation=False,
        max_iter=5,
        llm=get_llm(),
    )

# Publisher Agent: Publishes the article as a Markdown file
def create_publisher():
    return Agent(
        name="Publisher",
        role="Publishes the reviewed article as a .md file.",
        goal="Save the final article to a Markdown file.",
        backstory="You are responsible for publishing articles in Markdown format."
    )
