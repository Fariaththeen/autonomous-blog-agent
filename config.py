import os
import sys
from dotenv import load_dotenv
from groq import Groq
from tavily import TavilyClient
from tenacity import retry, stop_after_attempt, wait_exponential

# Load environment variables
load_dotenv(override=True)

# Configuration
GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_UTILITY_MODEL = "llama-3.1-8b-instant"
HF_IMAGE_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"


# Active Discovery Mode: "manual", "trend", "news", "db"
DISCOVERY_MODE = os.getenv("DISCOVERY_MODE", "news")
SCHEDULER_AUTO_APPROVE = os.getenv("SCHEDULER_AUTO_APPROVE", "True").lower() == "true"

# News Mode (GNews API) configuration
GNEWS_QUERY = "general OR world OR nation OR business OR technology OR entertainment OR sports OR science OR health"
TRUSTED_SOURCES = [
    "apnews.com",            # General / Wire
    "bloomberg.com",         # Business / Finance
    "technologyreview.com",  # Technology
    "reuters.com",           # General / Wire
    "ft.com",                # Business / Finance
    "bbc.com",               # International Broadcaster
    "nytimes.com",           # Investigative / News
    "nature.com",            # Science / Research
    "indiatimes.com",        # Indian General / National
    "thehindu.com",          # Indian Investigative / National
    "deccanchronicle.com",   # South Indian / Tamil Nadu Daily
    "newindianexpress.com"   # Regional Tamil Nadu News
]

# Google Trends configuration
GOOGLE_TRENDS_REGION = "US"

# Database configuration
DB_NAME = "blog_agent.db"

# Generated topics log file for deduplication
LOG_FILE = "generated_topics.txt"

# Verify API Keys
groq_api_key = os.getenv("GROQ_API_KEY")
tavily_api_key = os.getenv("TAVILY_API_KEY")
hf_api_key = os.getenv("HF_API_KEY")

if not groq_api_key:
    print("❌ Error: GROQ_API_KEY environment variable is not set.", file=sys.stderr)
    print("Please check your .env file in the project directory.", file=sys.stderr)
    sys.exit(1)

if not tavily_api_key:
    print("❌ Error: TAVILY_API_KEY environment variable is not set.", file=sys.stderr)
    print("Please check your .env file in the project directory.", file=sys.stderr)
    sys.exit(1)

if not hf_api_key:
    print("⚠️  Warning: HF_API_KEY is not set. Image generation will be skipped.", file=sys.stderr)

# Initialize clients
groq_client = Groq(api_key=groq_api_key)
tavily_client = TavilyClient(api_key=tavily_api_key)

# Global Usage and Cost Tracker (observability)
usage_tracker = {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0,
    "estimated_cost": 0.0
}

def track_groq_usage(action_name: str, usage):
    """Update running totals and print detailed usage statistics for a Groq API request."""
    if not usage:
        return
        
    prompt = usage.prompt_tokens
    completion = usage.completion_tokens
    total = usage.total_tokens
    
    # Cost calculation for llama-3.3-70b-versatile ($0.59/M prompt, $0.79/M completion)
    cost = (prompt * 0.59 / 1_000_000) + (completion * 0.79 / 1_000_000)
    
    usage_tracker["prompt_tokens"] += prompt
    usage_tracker["completion_tokens"] += completion
    usage_tracker["total_tokens"] += total
    usage_tracker["estimated_cost"] += cost
    
    print(f"📊 Groq Usage [{action_name}]: {total} tokens (Prompt: {prompt}, Completion: {completion}) | Cost: ${cost:.6f}")

# Retry decorator for transient API failures
api_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)

@api_retry
def _create_groq_completion_raw(model: str, messages: list, temperature: float = 0.7, response_format: dict = None, max_tokens: int = None):
    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature
    }
    if response_format:
        kwargs["response_format"] = response_format
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    try:
        return groq_client.chat.completions.create(**kwargs)
    except Exception as e:
        if ("rate_limit" in str(e).lower() or "429" in str(e)) and model == GROQ_MODEL:
            print(f"⚠️  Rate limit hit for premium model '{GROQ_MODEL}'. Falling back to utility model '{GROQ_UTILITY_MODEL}'...", file=sys.stderr)
            kwargs["model"] = GROQ_UTILITY_MODEL
            return groq_client.chat.completions.create(**kwargs)
        raise e
