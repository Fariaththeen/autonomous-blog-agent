import os
import sys
import json
import time
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pytrends.request import TrendReq
from config import (
    LOG_FILE, GOOGLE_TRENDS_REGION, GNEWS_QUERY,
    GROQ_UTILITY_MODEL, _create_groq_completion_raw,
    api_retry, track_groq_usage
)

@api_retry
def _fetch_trends_raw(url: str, headers: dict) -> bytes:
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code != 200:
        raise ValueError(f"HTTP status code: {response.status_code}")
    return response.content

@api_retry
def _fetch_news_raw(url: str, params: dict = None) -> dict:
    response = requests.get(url, params=params, timeout=10)
    if response.status_code != 200:
        raise ValueError(f"HTTP status code: {response.status_code}")
    return response.json()

def is_topic_generated(topic: str, log_file: str = LOG_FILE) -> bool:
    """Check if the topic was previously generated (case-insensitive)."""
    if not os.path.exists(log_file):
        return False
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            generated = [line.strip().lower() for line in f if line.strip()]
            return topic.lower().strip() in generated
    except Exception as e:
        print(f"⚠️  Error reading log file: {e}", file=sys.stderr)
        return False

def mark_topic_generated(topic: str, log_file: str = LOG_FILE):
    """Log the topic in the generated history file."""
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(topic.strip() + "\n")
        print(f"📜 Logged '{topic}' to {log_file} for deduplication.")
    except Exception as e:
        print(f"⚠️  Error writing to log file: {e}", file=sys.stderr)

def get_trending_topics(region: str = GOOGLE_TRENDS_REGION, num_topics: int = 5) -> list[str]:
    """Fetch trending searches from Google Trends RSS feed directly."""
    print(f"📊 Fetching trending topics from Google Trends RSS feed (region: {region})...")
    url = f"https://trends.google.com/trending/rss?geo={region.upper()}"
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    try:
        content = _fetch_trends_raw(url, headers)
        root = ET.fromstring(content)
        topics = []
        for item in root.findall(".//item"):
            title = item.find("title")
            if title is not None and title.text:
                topics.append(title.text.strip())
        if not topics:
            raise ValueError("No topics found in RSS feed.")
        return topics[:num_topics]
    except Exception as e:
        print(f"⚠️  Google Trends RSS request failed: {e}. Using local fallback topics.", file=sys.stderr)
        return [
            "Generative AI in Software Engineering",
            "Quantum Computing Advancements",
            "State of LLM Security and Guardrails",
            "Edge Computing and IoT Solutions",
            "Green Energy Innovations in Data Centers"
        ][:num_topics]

def get_news_topics(query: str = GNEWS_QUERY, num_articles: int = 5) -> list[str]:
    """Fetch latest headlines from GNews API."""
    print(f"📰 Fetching headlines from GNews API for query: '{query}'...")
    api_key = os.getenv("GNEWS_API_KEY")
    if not api_key:
        print("⚠️  Warning: GNEWS_API_KEY is not set in environment. Using fallback news topics.", file=sys.stderr)
        return [
            "Breakthroughs in Multimodal Artificial Intelligence",
            "How AI Agents are Transforming Enterprise Workflows",
            "The Rise of Open Source Models in Production",
            "GPU Supply Chain and the Scaling Law Controversy",
            "AI Regulatory Frameworks and Compliance Needs"
        ][:num_articles]
    
    from config import TRUSTED_SOURCES
    
    # We fetch a larger pool of articles (max=100) and then filter them programmatically
    # since GNews API does not support the "site:" query parameter in its search parser.
    url = "https://gnews.io/api/v4/search"
    params = {
        "q": query,
        "lang": "en",
        "max": 100 if TRUSTED_SOURCES else num_articles,
        "apikey": api_key
    }
    try:
        data = _fetch_news_raw(url, params=params)
        articles = data.get("articles", [])
        topics = []
        for article in articles:
            source_url = article.get("source", {}).get("url", "").lower()
            source_name = article.get("source", {}).get("name", "").lower()
            
            is_trusted = False
            if not TRUSTED_SOURCES:
                is_trusted = True
            else:
                for domain in TRUSTED_SOURCES:
                    if domain.lower() in source_url or domain.lower() in source_name:
                        is_trusted = True
                        break
            
            if is_trusted:
                title = article.get("title", "").strip()
                if title and title not in topics:
                    topics.append(title)
                    if len(topics) >= num_articles:
                        break
                        
        if not topics:
            # If trusted filtering yielded nothing, fallback to the top unfiltered articles
            print("⚠️  No articles from trusted sources found. Falling back to top unfiltered articles.", file=sys.stderr)
            for article in articles[:num_articles]:
                title = article.get("title", "").strip()
                if title:
                    topics.append(title)
                    
        if not topics:
            raise ValueError("No articles returned in response.")
        return topics
    except Exception as e:
        print(f"⚠️  GNews API request failed: {e}. Using local fallback news topics.", file=sys.stderr)
        return [
            "Breakthroughs in Multimodal Artificial Intelligence",
            "How AI Agents are Transforming Enterprise Workflows",
            "The Rise of Open Source Models in Production",
            "GPU Supply Chain and the Scaling Law Controversy",
            "AI Regulatory Frameworks and Compliance Needs"
        ][:num_articles]

def get_search_volume_score(topic: str) -> int:
    """Query Google Trends to estimate search volume interest average over time (score: 1 to 10)."""
    for attempt in range(3):
        try:
            pytrend = TrendReq()
            pytrend.build_payload(
                [topic],
                timeframe="today 12-m"
            )
            interest = pytrend.interest_over_time()
            if interest.empty:
                return 1
            avg_interest = interest[topic].mean()
            return min(10, max(1, round(avg_interest)))
        except Exception as e:
            if "429" in str(e):
                print(f"⚠️  Google Trends rate limited. Retrying in 30s... (Attempt {attempt+1}/3)")
                time.sleep(30)
            else:
                print(f"⚠️  Google Trends error: {e}")
                break
    return 5  # Safe fallback score

def get_news_score(topic: str) -> int:
    """Calculate timeliness news score based on article age from GNews (score: 1 to 10)."""
    api_key = os.getenv("GNEWS_API_KEY")
    if not api_key:
        return 5
    url = (
        f"https://gnews.io/api/v4/search?"
        f"q={topic}"
        f"&lang=en"
        f"&max=20"
        f"&apikey={api_key}"
    )
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        articles = data.get("articles", [])
        now = datetime.now(timezone.utc)
        score = 0
        for article in articles:
            published = datetime.fromisoformat(
                article["publishedAt"].replace("Z", "+00:00")
            )
            age_hours = (now - published).total_seconds() / 3600
            if age_hours <= 24:
                score += 10
            elif age_hours <= 48:
                score += 8
            elif age_hours <= 72:
                score += 5
            elif age_hours <= 168:  # 7 days
                score += 3
        
        final_score = min(10, max(1, round(score / 10)))
        return final_score
    except Exception as e:
        print(f"⚠️  Error in get_news_score for topic '{topic}': {e}", file=sys.stderr)
        return 5

def score_topics_batch(topics: list[str], mode: str = "news") -> dict[str, int]:
    """Rate a list of blog topics from 1 to 10 for search volume potential (trend mode) or timeliness (news mode)."""
    if not topics:
        return {}
    
    result_scores = {}
    if mode == "trend":
        print(f"📈 Scoring {len(topics)} topics using Google Trends search volume...")
        for topic in topics:
            score = get_search_volume_score(topic)
            print(f"  • '{topic}' -> Google Trends Avg Interest Score: {score}/10")
            result_scores[topic] = score
    elif mode == "news":
        print(f"📰 Scoring {len(topics)} topics using GNews timeliness...")
        for topic in topics:
            score = get_news_score(topic)
            print(f"  • '{topic}' -> GNews Timeliness Score: {score}/10")
            result_scores[topic] = score
    else:
        # Fallback for other modes
        for topic in topics:
            result_scores[topic] = 5
            
    return result_scores
