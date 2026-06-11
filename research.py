import sys
from concurrent.futures import ThreadPoolExecutor
from config import tavily_client, api_retry

@api_retry
def _search_tavily_raw(topic: str, max_results: int) -> dict:
    return tavily_client.search(
        query=topic,
        search_depth="basic",
        max_results=max_results,
        include_answer=True
    )

def research_topic(topic: str, max_results: int = 5) -> tuple[str, list[dict]]:
    """Gather relevant information from web search using parallel Tavily queries."""
    print(f"\n🔍 Synthesizing research for: '{topic}' using parallel search queries...")
    
    # We construct 3 distinct query angles
    queries = [
        (f"{topic}", "Overview & Core Facts"),
        (f"{topic} benefits case studies examples", "Benefits & Real-World Case Studies"),
        (f"{topic} challenges limitations future outlook", "Challenges & Future Outlook")
    ]
    
    seen_urls = set()
    
    def run_query(query_tuple):
        query, angle = query_tuple
        try:
            response = _search_tavily_raw(query, max_results=3)
            results = response.get('results', [])
            return angle, results
        except Exception as e:
            print(f"⚠️  Search angle '{angle}' failed: {e}", file=sys.stderr)
            return angle, []

    # Run searches in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = list(executor.map(run_query, queries))
        
    context = ""
    sources_list = []
    source_counter = 1
    
    for angle, results in futures:
        context += f"\n=== RESEARCH ANGLE: {angle} ===\n"
        if not results:
            context += "No results found for this angle.\n"
            continue
            
        for result in results:
            url = result.get('url', '')
            title = result.get('title', 'No Title')
            content = result.get('content', '')
            if len(content) > 1200:
                content = content[:1200] + "... [truncated]"
            
            # Formulate citation index
            if url and url not in seen_urls:
                seen_urls.add(url)
                sources_list.append({
                    "index": source_counter,
                    "title": title,
                    "url": url
                })
                current_source_idx = source_counter
                source_counter += 1
            else:
                match = [s["index"] for s in sources_list if s["url"] == url]
                current_source_idx = match[0] if match else 1
                
            context += f"[Source {current_source_idx}] Title: {title}\n"
            context += f"URL: {url}\n"
            context += f"Content: {content}\n\n"
            
    # Add summary citation key at the end
    context += "\n=== CITATION KEY ===\n"
    for src in sources_list:
        context += f"[{src['index']}] {src['title']}: {src['url']}\n"
        
    print(f"   Collected and synthesized {len(seen_urls)} unique sources from parallel research threads.")
    return context, sources_list
