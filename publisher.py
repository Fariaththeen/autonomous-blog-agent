import json
import os
import sys
from datetime import datetime

def save_blog(topic: str, content: str, seo_metadata: dict = None, advanced_seo: dict = None, image_path: str = None, category: str = None) -> str:
    """Save finalized blog content with metadata and featured image to a Next.js structured JSON file."""
    target_dir = "blog-platform/outputs"
    os.makedirs(target_dir, exist_ok=True)
    
    slug = seo_metadata.get("slug") if seo_metadata else None
    if not slug:
        slug = topic.replace(" ", "_").replace("/", "_")
        for char in ['?', '!', ':', '@', '#', '$', '%', '^', '*', '(', ')']:
            slug = slug.replace(char, "")
            
    filename = f"{target_dir}/{slug}.json"
    
    # Parse sections list from LLM content string
    sections_list = []
    cleaned_content = content.strip()
    
    # Remove markdown code block markers if present
    if cleaned_content.startswith("```"):
        first_line_end = cleaned_content.find("\n")
        if first_line_end != -1:
            cleaned_content = cleaned_content[first_line_end:].strip()
        if cleaned_content.endswith("```"):
            cleaned_content = cleaned_content[:-3].strip()
            
    # Try finding the outer-most JSON object brackets
    start_idx = cleaned_content.find("{")
    end_idx = cleaned_content.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        cleaned_content = cleaned_content[start_idx:end_idx+1]
        
    try:
        parsed_body = json.loads(cleaned_content)
        sections_list = parsed_body.get("sections", [])
    except Exception:
        # Graceful fallback: wrap raw string in a single default section
        sections_list = [
            {
                "heading": "Introduction",
                "content": content
            }
        ]
        
    # Get category (check optional category arg first, then seo metadata, default to General)
    post_category = category or (seo_metadata.get("category") if seo_metadata else "General")
    if not post_category:
        post_category = "General"
            
    # Construct structured post schema for Next.js build
    post_data = {
        "title": seo_metadata.get("seo_title", "") if seo_metadata else topic,
        "slug": slug,
        "category": post_category,
        "featured_image": os.path.basename(image_path) if image_path else None,
        "meta_description": seo_metadata.get("meta_description", "") if seo_metadata else "",
        "sections": sections_list,
        "faq_schema": advanced_seo.get("faq_schema", []) if advanced_seo else [],
        "observability": {
            "readability_grade": advanced_seo.get("readability_grade", "") if advanced_seo else "",
            "primary_keyword": seo_metadata.get("primary_keyword", "") if seo_metadata else "",
            "secondary_keywords": seo_metadata.get("secondary_keywords", []) if seo_metadata else [],
            "keyword_clusters": advanced_seo.get("keyword_clusters", {}) if advanced_seo else {},
            "internal_linking_suggestions": advanced_seo.get("internal_linking_suggestions", []) if advanced_seo else []
        }
    }
    
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(post_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Blog successfully saved to {filename}")
        return filename
    except Exception as e:
        print(f"❌ Error saving blog file: {e}", file=sys.stderr)
        raise e
