import sys
import json
from config import GROQ_UTILITY_MODEL, _create_groq_completion_raw, track_groq_usage

def generate_seo_metadata(topic: str) -> dict:
    """Generate SEO keywords, slug, SEO title, and meta description as a JSON object."""
    print("\n📈 Generating SEO Metadata & Keywords...")
    prompt = f"""For the topic "{topic}", return a JSON object containing the SEO metadata.
Ensure the response is a single JSON object matching this schema exactly:
{{
    "primary_keyword": "main target keyword",
    "secondary_keywords": ["keyword 1", "keyword 2", "keyword 3"],
    "slug": "url-friendly-lowercase-slug-with-hyphens",
    "seo_title": "compelling seo title under 60 characters containing the primary keyword",
    "meta_description": "compelling meta description under 160 characters"
}}"""
    try:
        response = _create_groq_completion_raw(
            model=GROQ_UTILITY_MODEL,
            messages=[
                {"role": "system", "content": "You are an expert SEO strategist. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        track_groq_usage("SEO Metadata Generation", response.usage)
        metadata = json.loads(response.choices[0].message.content)
        return metadata
    except Exception as e:
        print(f"⚠️  SEO Metadata generation failed: {e}. Using fallback placeholders.", file=sys.stderr)
        safe_slug = topic.lower().replace(" ", "-").replace("/", "-")
        for char in ['?', '!', ':', '@', '#', '$', '%', '^', '*', '(', ')']:
            safe_slug = safe_slug.replace(char, "")
        return {
            "primary_keyword": topic,
            "secondary_keywords": [],
            "slug": safe_slug,
            "seo_title": topic[:60],
            "meta_description": f"Read our latest article on {topic}."
        }

def generate_advanced_seo(topic: str, content: str, seo_metadata: dict) -> dict:
    """Analyze the final blog draft and generate internal linking, FAQ schema, keyword clustering, and readability grade."""
    print("🧠 Post-Generation Advanced SEO Analysis...")
    prompt = f"""Analyze the following blog post about "{topic}".
Provide an advanced SEO analysis returned strictly in JSON matching this schema:
{{
    "readability_grade": "Flesch-Kincaid readability grade level (e.g., 'Grade 8 (Conversational)')",
    "keyword_clusters": {{
        "Core Topic": ["list", "of", "keywords"],
        "Secondary Theme": ["list", "of", "keywords"]
    }},
    "internal_linking_suggestions": [
        "hyphenated-slug-for-related-page-1",
        "hyphenated-slug-for-related-page-2"
    ],
    "faq_schema": [
        {{
            "question": "question text?",
            "answer": "concise answer text based on the blog post."
        }},
        {{
            "question": "another question text?",
            "answer": "another concise answer text."
        }}
    ]
}}

BLOG POST CONTENT:
{content}
"""
    try:
        response = _create_groq_completion_raw(
            model=GROQ_UTILITY_MODEL,
            messages=[
                {"role": "system", "content": "You are a professional SEO auditor. Output only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.2
        )
        track_groq_usage("Advanced SEO Agent", response.usage)
        advanced_seo = json.loads(response.choices[0].message.content)
        return advanced_seo
    except Exception as e:
        print(f"⚠️  Advanced SEO analysis failed: {e}. Using fallback structure.", file=sys.stderr)
        return {
            "readability_grade": "Unknown",
            "keyword_clusters": {},
            "internal_linking_suggestions": [],
            "faq_schema": []
        }
