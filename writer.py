import sys
import re
import json
import requests
from config import GROQ_MODEL, _create_groq_completion_raw, track_groq_usage

def generate_blog(topic: str, research_context: str, custom_instructions: str = None, seo_metadata: dict = None, sources_list: list[dict] = None) -> str:
  """Generate initial blog post draft as a structured JSON object containing a list of sections."""
  print("✍️  Writing initial blog post draft (structured JSON)...")
  
  instructions_str = ""
  if custom_instructions:
    instructions_str = f"- Special Instructions: {custom_instructions}\n"
    
  seo_str = ""
  if seo_metadata:
    seo_str = f"""- Target SEO Title: {seo_metadata.get('seo_title', '')}
- Primary Keyword: {seo_metadata.get('primary_keyword', '')} (integrate naturally in the title/introduction, and at least one subheading)
- Secondary Keywords: {', '.join(seo_metadata.get('secondary_keywords', []))} (use them naturally throughout the body)
"""

  sources_str = ""
  if sources_list:
    sources_str = "Available Sources for Inline Citations (Use the exact URL inside the markdown link format):\n"
    for src in sources_list:
      sources_str += f"- Source Title: \"{src['title']}\" -> URL: {src['url']}\n"

  prompt = f"""You are an expert blogger. Write a well-structured, engaging, and comprehensive blog post about: "{topic}"

Use the research below to ensure accuracy.

RESEARCH:
{research_context}

{sources_str}

Requirements:
- Structural Sections: Generate the blog post body as a JSON object containing a list of sections. Do not output raw Markdown or HTML files directly.
- The JSON object must match this schema exactly:
{{
    "sections": [
        {{
            "heading": "Section Heading (e.g. Introduction)",
            "content": "Paragraphs of content for this section. Incorporate inline citations naturally using Markdown link format, e.g. [Source Title](URL)."
        }}
    ]
}}
- Word count: 800-1200 words across 3-5 sections total. Keep the tone conversational and engaging.
- CITATIONS: Wherever you use specific facts, statistics, or findings, you MUST insert inline citations linking directly to the source URLs using Markdown link format, e.g., `[Source Title](URL)`. Never use plain numbers like `[1]` or `[2]` - always expand them into clickable Markdown links with the source title and URL.
{seo_str}{instructions_str}- Ensure each section's content is detailed with multiple paragraphs. Avoid short summaries.
"""
  try:
    response = _create_groq_completion_raw(
      model=GROQ_MODEL,
      messages=[
        {"role": "system", "content": "You are a professional blog writer. Always respond with valid JSON matching the requested format."},
        {"role": "user", "content": prompt}
      ],
      response_format={"type": "json_object"},
      temperature=0.7,
      max_tokens=4096
    )
    track_groq_usage("Initial Blog Generation", response.usage)
    return response.choices[0].message.content
  except Exception as e:
    print(f"❌ Error during writing phase: {e}", file=sys.stderr)
    raise e

def validate_urls(sources_list: list[dict]) -> list[dict]:
    """Validate that every source URL is reachable and returns HTTP 200."""
    if not sources_list:
        return []
    print("🌐 Validating source URLs...")
    results = []
    for src in sources_list:
        url = src.get("url")
        if not url:
            continue
        try:
            # Send GET request with a short timeout and stream=True to check headers quickly
            response = requests.get(
                url,
                allow_redirects=True,
                timeout=5,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                stream=True
            )
            results.append({
                "title": src.get("title", ""),
                "url": url,
                "status_code": response.status_code,
                "valid": response.status_code == 200
            })
        except Exception as e:
            results.append({
                "title": src.get("title", ""),
                "url": url,
                "status_code": None,
                "valid": False,
                "error": str(e)
            })
    return results

def extract_citations(blog_content: str) -> list[tuple[str, str]]:
    """Extract markdown inline citations [Title](URL) from draft content."""
    return re.findall(r'\[(.*?)\]\((.*?)\)', blog_content)

def validate_citations(blog_content: str, sources_list: list[dict]) -> list[dict]:
    """Compare extracted citations in draft content against allowed sourced URLs."""
    citations = extract_citations(blog_content)
    allowed_urls = {src["url"] for src in sources_list if "url" in src} if sources_list else set()
    report = []
    for title, url in citations:
        report.append({
            "citation_title": title,
            "citation_url": url,
            "valid": url in allowed_urls
        })
    return report

def fact_check_blog(topic: str, draft: str, research_context: str, sources_list: list[dict] = None) -> tuple[str, str]:
  """Perform self-verification to ensure the blog content aligns with the gathered research."""
  print("🛡️  Running fact-check and self-verification...")
  
  # Run URL validation and citation check
  url_report = validate_urls(sources_list)
  citation_report = validate_citations(draft, sources_list)
  
  sources_str = ""
  if sources_list:
    sources_str = "Available Sources for Verification (Verify links exist and are correct):\n"
    for src in sources_list:
      sources_str += f"- Source Title: \"{src['title']}\" -> URL: {src['url']}\n"
      
  prompt = f"""You are an expert fact-checker and editor. Analyze the generated blog post draft below against the provided research context and available sources.

RESEARCH CONTEXT:
{research_context}

{sources_str}

URL VALIDATION REPORT:
{json.dumps(url_report, indent=2)}

CITATION VALIDATION REPORT:
{json.dumps(citation_report, indent=2)}

Any invalid URLs or citations must be removed or corrected.

BLOG DRAFT (Structured JSON):
{draft}

Tasks:
1. Identify any factual discrepancies, hallucinated claims, or incorrect statistics in the blog post relative to the research context.
2. Verify that the inline citations (e.g., `[Source Title](URL)`) are correct and match the facts they support. If any citation is missing, or is written as a plain bracketed number (like `[1]`), convert it into a full Markdown link citation `[Source Title](URL)` using the matching source from the list.
3. Produce a final, corrected version of the blog post. It must retain the exact same structured JSON schema:
{{
    "sections": [
        {{
            "heading": "Section Heading",
            "content": "Corrected paragraphs of content with full Markdown link citations..."
        }}
    ]
}}
4. Ensure the corrected version maintains all original requirements (e.g., H2/H3 subheadings, meta description, word count of 800-1200 words, conversational tone, and working markdown inline citations).

Provide your response. To ensure easy parsing, format your response exactly in two sections:
--- FACT-CHECK RESULTS ---
[Describe any discrepancies found and what was corrected, or write "No factual errors found."]

--- FINAL BLOG POST ---
[Insert the complete, corrected JSON object here]
"""
  try:
    response = _create_groq_completion_raw(
      model=GROQ_MODEL,
      messages=[
        {"role": "system", "content": "You are an expert editor and fact-checker. Always output the final blog post section as valid JSON."},
        {"role": "user", "content": prompt}
      ],
      temperature=0.2,
      max_tokens=4096
    )
    track_groq_usage("Fact-Check & Verification", response.usage)
    content = response.choices[0].message.content
    
    # Parse output
    if "--- FINAL BLOG POST ---" in content:
      parts = content.split("--- FINAL BLOG POST ---")
      fact_check_report = parts[0].replace("--- FACT-CHECK RESULTS ---", "").strip()
      final_blog = parts[1].strip()
    else:
      fact_check_report = "Completed fact-check verification."
      final_blog = content.strip()
      
    return fact_check_report, final_blog
  except Exception as e:
    print(f"⚠️  Warning: Fact check run encountered an error: {e}. Falling back to initial draft.", file=sys.stderr)
    return "Fact-check skipped due to api error.", draft
