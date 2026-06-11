import os
import sys
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from typing_extensions import TypedDict

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# Import modular components
from config import DISCOVERY_MODE, GOOGLE_TRENDS_REGION, GNEWS_QUERY, usage_tracker
from database import get_pending_db_topic, update_db_topic_status, log_observability_to_db
from discovery import is_topic_generated, mark_topic_generated, get_trending_topics, get_news_topics, score_topics_batch
from research import research_topic
from seo import generate_seo_metadata, generate_advanced_seo
from writer import generate_blog, fact_check_blog
from image_generator import generate_image_prompt, generate_blog_image
from publisher import save_blog

# Import LLM configuration tools for feedback analysis
from config import GROQ_UTILITY_MODEL, _create_groq_completion_raw, track_groq_usage

# Define the Graph State Schema
class BlogAgentState(TypedDict):
    # Topic discovery inputs
    topic: str
    discovery_mode: str
    topic_id: Optional[int]
    custom_instructions: Optional[str]
    category: Optional[str]
    predefined_research: Optional[str]
    auto_approve: bool
    
    # Research and planning data
    research_context: str
    sources_list: List[Dict[str, Any]]
    seo_metadata: Dict[str, Any]
    
    # Content drafting and refinement
    draft_blog: str
    fact_check_report: str
    final_blog: str
    revision_count: int
    
    # Image Generation
    image_prompt: str
    image_path: Optional[str]
    
    # SEO Audit
    advanced_seo: Dict[str, Any]
    
    # Outcomes
    saved_filepath: Optional[str]

    # Human feedback loop fields
    feedback: Optional[str]
    content_feedback: Optional[str]
    image_feedback: Optional[str]
    feedback_action: Optional[str]

# Feedback analysis helper node using utility LLM
def analyze_feedback(feedback: str, current_state: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze natural language feedback to classify affected component and extract overrides."""
    print("🧠 Analyzing user feedback using LLM...")
    
    prompt = f"""You are an AI assistant analyzing user feedback for an autonomous blog post generator.
The user is reviewing the current draft and has provided feedback.

CURRENT BLOG STATE:
- Active Topic: "{current_state.get('topic', '')}"
- Primary Keyword: "{current_state.get('seo_metadata', {}).get('primary_keyword', '')}"
- SEO Title: "{current_state.get('seo_metadata', {}).get('seo_title', '')}"
- Meta Description: "{current_state.get('seo_metadata', {}).get('meta_description', '')}"
- Slug: "{current_state.get('seo_metadata', {}).get('slug', '')}"

USER FEEDBACK:
"{feedback}"

Tasks:
1. Determine what the user wants to change. Classify it into one of these actions:
   - "research": If the user wants to change the overall topic focus, perspective, scope, or direction of the blog (requires new research).
   - "seo": If the user wants to update SEO metadata (primary keyword, secondary keywords, title, meta description, or slug) directly.
   - "content": If the user wants to modify, rewrite, expand, summarize, or change the tone, style, or structure of the blog content itself.
   - "image": If the user wants to change, modify, or regenerate the featured image/visual requirements.
   - "publish": If the user approved it or feedback is empty.
2. Extract the relevant parameters:
   - For "research": Extract the new/updated topic string.
   - For "content": Extract the content rewrite instructions.
   - For "image": Extract the new image generation prompt instructions.
   - For "seo": Extract the updated fields (seo_title, primary_keyword, secondary_keywords, meta_description, slug).

You MUST output your response strictly as a JSON object matching this schema:
{{
    "action": "research" | "seo" | "content" | "image" | "publish",
    "updated_topic": "new topic string or null",
    "content_instructions": "rewrite instructions or null",
    "image_instructions": "image overrides or null",
    "seo_updates": {{
        "seo_title": "new title or null",
        "primary_keyword": "new keyword or null",
        "secondary_keywords": ["keyword1", "keyword2"] or null,
        "meta_description": "new description or null",
        "slug": "new slug or null"
    }}
}}
Do not write any other conversational text outside the JSON."""

    try:
        response = _create_groq_completion_raw(
            model=GROQ_UTILITY_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful feedback analyzer. Always output strictly valid JSON matching the schema."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0
        )
        track_groq_usage("Feedback Analysis", response.usage)
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"⚠️ Error in feedback analyzer LLM call: {e}", file=sys.stderr)
        return {"action": "content", "content_instructions": feedback}

# Node 1: Topic Discovery Node
def discover_topic_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Discover Topic] Selecting a topic...")
    mode = state.get("discovery_mode", DISCOVERY_MODE)
    topic = state.get("topic", "").strip()
    
    topic_id = state.get("topic_id")
    custom_instructions = state.get("custom_instructions")
    predefined_research = state.get("predefined_research")
    category = state.get("category")
    
    if topic:
        print(f"📌 Using pre-specified topic: '{topic}'")
        return {
            "topic": topic,
            "discovery_mode": mode,
            "revision_count": 0
        }
        
    if mode == "manual":
        # In automated REST context, if topic was not provided, manual mode can't prompt.
        # But if we are in manual CLI mode, we can prompt or throw.
        raise ValueError("Manual topic is required in the initial graph state.")
        
    elif mode == "trend":
        trends = get_trending_topics(region=GOOGLE_TRENDS_REGION, num_topics=5)
        print("\n📈 Trending Google Topics found:")
        for idx, t in enumerate(trends, 1):
            print(f"  {idx}. {t}")
        
        available_trends = [t for t in trends if not is_topic_generated(t)]
        if not available_trends:
            raise ValueError("All trending topics have already been generated recently.")
            
        scores_dict = score_topics_batch(available_trends, mode="trend")
        topics_with_scores = []
        for t in available_trends:
            score = scores_dict.get(t, 5)
            topics_with_scores.append((t, score))
            print(f"  • '{t}' -> Score: {score}/10")
            
        best_topic, best_score = max(topics_with_scores, key=lambda x: x[1])
        print(f"\n🎯 Selected top trend: '{best_topic}' (Score: {best_score}/10)")
        return {
            "topic": best_topic,
            "discovery_mode": mode,
            "revision_count": 0
        }
        
    elif mode == "news":
        headlines = get_news_topics(query=GNEWS_QUERY, num_articles=5)
        print("\n📰 Latest News Headlines found:")
        for idx, h in enumerate(headlines, 1):
            print(f"  {idx}. {h}")
            
        available_headlines = [h for h in headlines if not is_topic_generated(h)]
        if not available_headlines:
            raise ValueError("All news headlines have already been generated recently.")
            
        scores_dict = score_topics_batch(available_headlines, mode="news")
        topics_with_scores = []
        for h in available_headlines:
            score = scores_dict.get(h, 5)
            topics_with_scores.append((h, score))
            print(f"  • '{h}' -> Score: {score}/10")
            
        best_topic, best_score = max(topics_with_scores, key=lambda x: x[1])
        print(f"\n🎯 Selected top headline: '{best_topic}' (Score: {best_score}/10)")
        return {
            "topic": best_topic,
            "discovery_mode": mode,
            "revision_count": 0
        }
        
    elif mode == "db":
        db_item = None
        while True:
            item = get_pending_db_topic()
            if not item:
                raise ValueError("No pending topics found in SQLite database queue.")
            t_id, t_text, inst, res, cat = item
            if is_topic_generated(t_text):
                print(f"📜 Topic '{t_text}' (ID: {t_id}) has already been generated. Marking completed...")
                update_db_topic_status(t_id, "completed")
            else:
                db_item = item
                break
                
        t_id, t_text, inst, res, cat = db_item
        print(f"\n📥 Retrieved Pending DB Topic (ID: {t_id}): '{t_text}'")
        return {
            "topic": t_text,
            "topic_id": t_id,
            "custom_instructions": inst,
            "predefined_research": res,
            "category": cat,
            "discovery_mode": mode,
            "revision_count": 0
        }
    else:
        raise ValueError(f"Unknown discovery mode: '{mode}'")

# Node 2: Deep Research Node
def conduct_research_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Deep Research] Reviewing and gathering research...")
    topic = state["topic"]
    
    if state.get("predefined_research"):
        print("🔍 Loading predefined research context from state...")
        return {
            "research_context": state["predefined_research"],
            "sources_list": []
        }
        
    research_context, sources_list = research_topic(topic)
    return {
        "research_context": research_context,
        "sources_list": sources_list
    }

# Node 3: Plan SEO Node
def plan_seo_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Plan SEO] Generating SEO Metadata...")
    if state.get("seo_metadata") and state.get("feedback_action") == "seo":
        print("📈 Preserving custom SEO updates from user feedback.")
        return {
            "seo_metadata": state["seo_metadata"]
        }
    seo_metadata = generate_seo_metadata(state["topic"])
    print(f"📈 SEO Metadata: {json.dumps(seo_metadata, indent=2)}")
    return {
        "seo_metadata": seo_metadata
    }

# Node 4: Write Draft Node
def write_draft_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Write Draft] Generating blog post draft...")
    
    # If we are in a revision loop, pass the previous factcheck report as custom feedback instructions
    rev_count = state.get("revision_count", 0)
    instructions = state.get("custom_instructions") or ""
    
    # Check for content feedback from human approval gate
    content_fb = state.get("content_feedback")
    if content_fb:
        print(f"🔄 Applying user content feedback instructions: '{content_fb}'")
        instructions = instructions + f"\n- USER REVISION INSTRUCTIONS (INCORPORATE THIS): {content_fb}\n"
    elif rev_count > 0 and state.get("fact_check_report"):
        print(f"🔄 Revision pass #{rev_count} using feedback from fact-checker.")
        feedback_instructions = f"\n- REVISION FEEDBACK (PLEASE INCORPORATE THESE EDITS): {state['fact_check_report']}\n"
        instructions = instructions + feedback_instructions
        
    draft = generate_blog(
        topic=state["topic"],
        research_context=state["research_context"],
        custom_instructions=instructions if instructions else None,
        seo_metadata=state["seo_metadata"],
        sources_list=state["sources_list"]
    )
    return {
        "draft_blog": draft,
        "content_feedback": None # Clear content feedback after drafting
    }

# Node 5: Fact Check Node
def fact_check_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Fact Check] Verifying content accuracy and citations...")
    fact_check_report, final_blog = fact_check_blog(
        topic=state["topic"],
        draft=state["draft_blog"],
        research_context=state["research_context"],
        sources_list=state["sources_list"]
    )
    
    print("\n📋 Fact-Check Report Summary:")
    print(fact_check_report[:300] + "...\n")
    
    new_rev = state.get("revision_count", 0) + 1
    return {
        "fact_check_report": fact_check_report,
        "final_blog": final_blog,
        "revision_count": new_rev
    }

# Node 5b: Prepare Post Node (Pass-through for parallel branching)
def prepare_post_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Prepare Post] Fact-check complete. Branching into parallel tasks...")
    return {}

# Routing logic for fact check loop
def route_after_fact_check(state: BlogAgentState) -> str:
    report = state.get("fact_check_report", "").lower()
    rev_count = state.get("revision_count", 0)
    
    # Check if the report indicates any errors or issues to correct
    # If the report indicates errors and we haven't hit the 3-attempt limit, route to revise (which goes to write_draft)
    has_issues = False
    for indicator in ["discrepancy", "hallucinated", "incorrect statistic", "citation error", "factual error"]:
        if indicator in report:
            has_issues = True
            break
            
    if has_issues and rev_count < 3:
        print(f"⚠️  Fact-check detected issues. Revision required (Count: {rev_count}/3). Routing back to Writer...")
        return "revise"
    
    print("✅ Fact-check passed or revision limit reached. Branching into Image Generation and SEO Auditing in parallel...")
    return "proceed"

# Node 6: Generate Image Node (Parallel Branch 1)
def generate_image_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Generate Image] Generating featured blog image...")
    topic = state["topic"]
    primary_kw = state["seo_metadata"].get("primary_keyword", topic)
    
    # Check if there is image feedback override
    image_fb = state.get("image_feedback")
    if image_fb:
        print(f"🎨 Generating image prompt with visual overrides: '{image_fb}'")
        image_prompt = generate_image_prompt(topic, primary_kw, feedback=image_fb)
    else:
        image_prompt = generate_image_prompt(topic, primary_kw)
        
    print(f"🎨 Visual Prompt: {image_prompt}")
    
    slug = state["seo_metadata"].get("slug")
    if not slug:
        slug = topic.replace(" ", "_").replace("/", "_")
        for char in ['?', '!', ':', '@', '#', '$', '%', '^', '*', '(', ')']:
            slug = slug.replace(char, "")
            
    target_image_path = f"blog-platform/public/images/{slug}.png"
    
    image_path = None
    if generate_blog_image(image_prompt, target_image_path):
        image_path = target_image_path
        
    return {
        "image_prompt": image_prompt,
        "image_path": image_path,
        "image_feedback": None # Clear image feedback after generation
    }

# Node 7: SEO Audit Node (Parallel Branch 2)
def seo_audit_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: SEO Audit] Performing advanced SEO audit...")
    advanced_seo = generate_advanced_seo(
        topic=state["topic"],
        content=state["final_blog"],
        seo_metadata=state["seo_metadata"]
    )
    print("📈 Advanced SEO audit completed.")
    return {
        "advanced_seo": advanced_seo
    }

# Node 8: Publish Node (Join & Save)
def publish_post_node(state: BlogAgentState) -> Dict[str, Any]:
    print("🤖 [Node: Publish & Save] Finalizing post details...")
    
    # Check if we have received natural language feedback from human approval gate
    feedback = state.get("feedback")
    if feedback and feedback.strip():
        print(f"📥 Received User Feedback: '{feedback}'")
        analysis = analyze_feedback(feedback.strip(), state)
        action = analysis.get("action", "content")
        print(f"🎯 Feedback Analyzer classified action as: {action.upper()}")
        
        updates = {
            "feedback_action": action,
            "feedback": None # Reset feedback so we don't loop endlessly
        }
        
        if action == "research":
            new_topic = analysis.get("updated_topic") or state["topic"]
            print(f"🔄 Routing back to Research for updated topic: '{new_topic}'")
            updates["topic"] = new_topic
            updates["predefined_research"] = None # Force Tavily research
            updates["revision_count"] = 0
            
        elif action == "seo":
            seo_updates = analysis.get("seo_updates") or {}
            current_seo = state.get("seo_metadata", {}).copy()
            for k, v in seo_updates.items():
                if v:
                    current_seo[k] = v
            print(f"🔄 Routing back to Write Draft with updated SEO parameters: {current_seo}")
            updates["seo_metadata"] = current_seo
            
        elif action == "content":
            instructions = analysis.get("content_instructions") or feedback
            print(f"🔄 Routing back to Write Draft with content instructions: '{instructions}'")
            updates["content_feedback"] = instructions
            updates["revision_count"] = state.get("revision_count", 0) + 1
            
        elif action == "image":
            image_instr = analysis.get("image_instructions") or feedback
            print(f"🔄 Routing back to Generate Image with overrides: '{image_instr}'")
            updates["image_feedback"] = image_instr
            
        return updates

    topic = state["topic"]
    final_blog = state["final_blog"]
    seo_metadata = state["seo_metadata"]
    advanced_seo = state["advanced_seo"]
    image_path = state.get("image_path")
    mode = state.get("discovery_mode", "manual")
    topic_id = state.get("topic_id")
    
    # Save the blog file to outputs/
    filepath = save_blog(
        topic=topic,
        content=final_blog,
        seo_metadata=seo_metadata,
        advanced_seo=advanced_seo,
        image_path=image_path,
        category=state.get("category")
    )
    
    # Mark generated
    mark_topic_generated(topic)
    
    # Update SQLite database if queue topic
    if mode == "db" and topic_id is not None:
        update_db_topic_status(topic_id, "completed")
        
    # Log Observability Metrics
    log_observability_to_db(
        topic=topic,
        mode=mode,
        prompt=usage_tracker['prompt_tokens'],
        completion=usage_tracker['completion_tokens'],
        total=usage_tracker['total_tokens'],
        cost=usage_tracker['estimated_cost']
    )
    
    return {
        "saved_filepath": filepath,
        "feedback_action": "publish"
    }

# Construct the Graph
workflow = StateGraph(BlogAgentState)

# Add Nodes
workflow.add_node("discover_topic", discover_topic_node)
workflow.add_node("conduct_research", conduct_research_node)
workflow.add_node("plan_seo", plan_seo_node)
workflow.add_node("write_draft", write_draft_node)
workflow.add_node("fact_check_draft", fact_check_node)
workflow.add_node("prepare_post", prepare_post_node)
workflow.add_node("generate_image", generate_image_node)
workflow.add_node("seo_audit", seo_audit_node)
workflow.add_node("publish_post", publish_post_node)

# Set Static Edges
workflow.set_entry_point("discover_topic")
workflow.add_edge("discover_topic", "conduct_research")
workflow.add_edge("conduct_research", "plan_seo")
workflow.add_edge("plan_seo", "write_draft")
workflow.add_edge("write_draft", "fact_check_draft")

# Add Conditional Factcheck Routing Edge
workflow.add_conditional_edges(
    "fact_check_draft",
    route_after_fact_check,
    {
        "revise": "write_draft",
        "proceed": "prepare_post",
    }
)

# Both parallel branches from prepare_post
workflow.add_edge("prepare_post", "generate_image")
workflow.add_edge("prepare_post", "seo_audit")

# Routing logic for feedback loop or final publish
def route_after_publish_or_feedback(state: BlogAgentState) -> str:
    action = state.get("feedback_action", "publish")
    if action == "research":
        return "research"
    elif action == "seo":
        return "seo"
    elif action == "content":
        return "content"
    elif action == "image":
        return "image"
    else:
        return "publish"

# Both parallel branches join at publish_post
workflow.add_edge("generate_image", "publish_post")
workflow.add_edge("seo_audit", "publish_post")

# Add Conditional Feedback/Publish Routing Edge from publish_post
workflow.add_conditional_edges(
    "publish_post",
    route_after_publish_or_feedback,
    {
        "publish": END,
        "research": "conduct_research",
        "seo": "plan_seo",
        "content": "write_draft",
        "image": "generate_image"
    }
)

# Compile the graph with a Memory checkpointer and an Interrupt before publishing
checkpointer = MemorySaver()
blog_graph = workflow.compile(
    checkpointer=checkpointer,
    interrupt_before=["publish_post"]
)
