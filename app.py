import os
import sys
import sqlite3
import uuid
import yaml
from typing import List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Import modular components
import config
from apscheduler.schedulers.background import BackgroundScheduler
from config import DB_NAME
from database import init_db, get_pending_db_topic, update_db_topic_status, log_observability_to_db
from discovery import is_topic_generated
from blog_graph import blog_graph

# Initialize FastAPI app
app = FastAPI(
    title="AI Blog Agent API",
    description="Backend API for managing the Autonomous AI Blog Generation Agent using LangGraph",
    version="1.0.0"
)

# Enable CORS for frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from datetime import datetime
active_threads_db = {}

# Ensure blog-platform directories exist
os.makedirs("blog-platform/outputs", exist_ok=True)
os.makedirs("blog-platform/public/images", exist_ok=True)

# Mount outputs folder to serve generated JSON files statically
app.mount("/outputs", StaticFiles(directory="blog-platform/outputs"), name="outputs")

# Mount public/images folder to serve generated images statically
app.mount("/blog-platform/public/images", StaticFiles(directory="blog-platform/public/images"), name="images")

# Pydantic Schemas
class TopicCreate(BaseModel):
    topic: str
    instructions: Optional[str] = None
    category: Optional[str] = "General"

class TopicResponse(BaseModel):
    id: int
    topic: str
    instructions: Optional[str] = None
    research_context: Optional[str] = None
    category: Optional[str] = None
    status: str
    created_at: str

class TopicStatusUpdate(BaseModel):
    status: str

class ObservabilityLogResponse(BaseModel):
    id: int
    timestamp: str
    topic: str
    discovery_mode: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: float

class ManualGenerateRequest(BaseModel):
    topic: str
    custom_instructions: Optional[str] = None
    auto_approve: Optional[bool] = False

class ApproveRequest(BaseModel):
    approved: bool
    edited_content: Optional[str] = None
    feedback: Optional[str] = None

class DiscoveryModeUpdateRequest(BaseModel):
    discovery_mode: str
    auto_approve: Optional[bool] = None

class PostMetadata(BaseModel):
    filename: str
    title: str
    slug: str
    primary_keyword: str
    secondary_keywords: List[str]
    meta_description: str
    featured_image: Optional[str] = None
    readability_grade: Optional[str] = None
    faq_schema: Optional[List[dict]] = None

# Initialize scheduler
scheduler = BackgroundScheduler()

def run_automated_generation():
    """Scheduled task to execute the autonomous blog generation flow."""
    import config
    import uuid
    from database import get_pending_db_topic, update_db_topic_status
    
    mode = config.DISCOVERY_MODE
    print(f"🕐 [Scheduler] Triggering scheduled run with mode: {mode.upper()}")
    
    if mode == "manual":
        print("🕐 [Scheduler] Mode is MANUAL. Skipping automated run.")
        return
        
    initial_state = {
        "discovery_mode": mode,
        "auto_approve": config.SCHEDULER_AUTO_APPROVE,  # Configurable auto-publish
        "revision_count": 0
    }
    
    if mode == "db":
        db_item = get_pending_db_topic()
        if not db_item:
            print("🕐 [Scheduler] Mode is DB, but no pending topics found. Skipping.")
            return
        topic_id, topic, custom_instructions, predefined_research, category = db_item
        initial_state["topic"] = topic
        initial_state["topic_id"] = topic_id
        initial_state["custom_instructions"] = custom_instructions
        initial_state["predefined_research"] = predefined_research
        initial_state["category"] = category
        update_db_topic_status(topic_id, "processing")
        
    thread_id = f"auto_{str(uuid.uuid4())[:8]}"
    config_settings = {"configurable": {"thread_id": thread_id}}
    active_threads_db[thread_id] = {
        "topic": initial_state.get("topic") or f"Scheduled {mode.upper()} run",
        "discovery_mode": mode,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    try:
        blog_graph.invoke(initial_state, config_settings)
        # Check if the graph has paused at the interrupt before publishing
        state = blog_graph.get_state(config_settings)
        if state.next:
            if config.SCHEDULER_AUTO_APPROVE:
                print("🤖 [Scheduler] Auto-approving and publishing scheduled blog post...")
                blog_graph.invoke(None, config_settings)
                print(f"✅ [Scheduler] Scheduled run completed and published successfully. Thread: {thread_id}")
            else:
                print(f"🛑 [Scheduler] Scheduled run paused for human verification. Thread: {thread_id}")
    except Exception as e:
        print(f"❌ [Scheduler] Scheduled run failed: {e}", file=sys.stderr)
        if mode == "db" and "topic_id" in initial_state:
            update_db_topic_status(initial_state["topic_id"], "pending")

def update_env_config(mode: str, auto_approve: bool):
    """Helper to rewrite DISCOVERY_MODE and SCHEDULER_AUTO_APPROVE in the local .env configuration."""
    env_path = ".env"
    lines = []
    mode_set = False
    approve_set = False
    
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("DISCOVERY_MODE="):
                    lines.append(f"DISCOVERY_MODE={mode}\n")
                    mode_set = True
                elif line.strip().startswith("SCHEDULER_AUTO_APPROVE="):
                    lines.append(f"SCHEDULER_AUTO_APPROVE={str(auto_approve)}\n")
                    approve_set = True
                else:
                    lines.append(line)
                    
    if not mode_set:
        lines.append(f"DISCOVERY_MODE={mode}\n")
    if not approve_set:
        lines.append(f"SCHEDULER_AUTO_APPROVE={str(auto_approve)}\n")
        
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

# Ensure SQLite DB is initialized on startup
@app.on_event("startup")
def startup_event():
    init_db()
    # Schedule automated run daily at 14:58 for testing (change back to hour=0, minute=0 for midnight)
    scheduler.add_job(run_automated_generation, "cron", hour=15, minute=48)
    scheduler.start()
    print("🕐 [Startup] APScheduler started in background (configured for 14:52).")

# Helper function to query the DB
def run_db_query(query: str, params: tuple = (), fetchall: bool = True):
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute(query, params)
        if fetchall:
            result = cursor.fetchall()
        else:
            result = cursor.fetchone()
        conn.commit()
        conn.close()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

# Helper to parse YAML front-matter using standard PyYAML
def parse_front_matter(content: str) -> tuple[dict, str]:
    metadata = {
        "title": "Untitled",
        "slug": "",
        "primary_keyword": "",
        "secondary_keywords": [],
        "meta_description": "",
        "featured_image": None,
        "readability_grade": None,
        "faq_schema": []
    }
    body = content
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                yaml_data = yaml.safe_load(parts[1])
                if isinstance(yaml_data, dict):
                    for k, v in yaml_data.items():
                        if k == "seo_title":
                            metadata["title"] = v
                        elif k == "title" and "seo_title" in yaml_data:
                            metadata["title"] = yaml_data.get("title") or yaml_data.get("seo_title")
                        else:
                            metadata[k] = v
            except Exception as e:
                print(f"⚠️ Error parsing YAML front matter: {e}", file=sys.stderr)
            body = parts[2].strip()
    return metadata, body

# Background task runner for graph start
def run_graph_task(initial_state: dict, thread_id: str):
    try:
        config = {"configurable": {"thread_id": thread_id}}
        blog_graph.invoke(initial_state, config)
        # If auto_approve is True, check if paused and auto-resume to publish
        if initial_state.get("auto_approve"):
            state = blog_graph.get_state(config)
            if state.next == ("publish_post",):
                print(f"⚡ Auto-approval enabled. Auto-publishing thread {thread_id}...")
                blog_graph.invoke(None, config)
    except Exception as e:
        print(f"❌ Background graph execution failed for thread {thread_id}: {e}", file=sys.stderr)
        # If it was a database queue item, reset the status to pending
        mode = initial_state.get("discovery_mode")
        topic_id = initial_state.get("topic_id")
        if mode == "db" and topic_id is not None:
            update_db_topic_status(topic_id, "pending")

# Background task runner for graph resume (approval)
def run_graph_resume_task(thread_id: str):
    try:
        config = {"configurable": {"thread_id": thread_id}}
        blog_graph.invoke(None, config)
    except Exception as e:
        print(f"❌ Background graph resume failed for thread {thread_id}: {e}", file=sys.stderr)

# API Routes
@app.get("/")
def read_root():
    return {"status": "online", "message": "AI Blog Agent backend server (LangGraph-orchestrated) is running."}

@app.get("/api/topics", response_model=List[TopicResponse])
def get_topics(status: Optional[str] = Query(None, description="Filter by status: pending or completed")):
    query = "SELECT id, topic, instructions, research_context, category, status, created_at FROM blog_queue"
    params = ()
    if status:
        query += " WHERE status = ?"
        params = (status,)
    query += " ORDER BY id DESC"
    
    rows = run_db_query(query, params)
    return [
        TopicResponse(
            id=r[0], topic=r[1], instructions=r[2],
            research_context=r[3], category=r[4], status=r[5], created_at=r[6]
        ) for r in rows
    ]

@app.post("/api/topics", response_model=TopicResponse)
def create_topic(payload: TopicCreate):
    query = "INSERT INTO blog_queue (topic, instructions, category, status) VALUES (?, ?, ?, 'pending')"
    run_db_query(query, (payload.topic, payload.instructions, payload.category), fetchall=False)
    
    row = run_db_query("SELECT id, topic, instructions, research_context, category, status, created_at FROM blog_queue ORDER BY id DESC LIMIT 1", fetchall=False)
    return TopicResponse(
        id=row[0], topic=row[1], instructions=row[2],
        research_context=row[3], category=row[4], status=row[5], created_at=row[6]
    )

@app.put("/api/topics/{topic_id}/status", response_model=dict)
def update_topic_status_route(topic_id: int, payload: TopicStatusUpdate):
    update_db_topic_status(topic_id, payload.status)
    return {"message": f"Topic status updated to '{payload.status}' successfully."}

@app.delete("/api/topics/{topic_id}", response_model=dict)
def delete_topic(topic_id: int):
    run_db_query("DELETE FROM blog_queue WHERE id = ?", (topic_id,), fetchall=False)
    return {"message": f"Topic ID {topic_id} deleted successfully."}

@app.get("/api/logs", response_model=List[ObservabilityLogResponse])
def get_logs():
    rows = run_db_query("SELECT id, timestamp, topic, discovery_mode, prompt_tokens, completion_tokens, total_tokens, estimated_cost FROM observability_log ORDER BY id DESC")
    return [
        ObservabilityLogResponse(
            id=r[0], timestamp=r[1], topic=r[2], discovery_mode=r[3],
            prompt_tokens=r[4], completion_tokens=r[5], total_tokens=r[6], estimated_cost=r[7]
        ) for r in rows
    ]

@app.get("/api/posts", response_model=List[PostMetadata])
def get_posts():
    posts = []
    if not os.path.exists("blog-platform/outputs"):
        return posts
        
    for filename in sorted(os.listdir("blog-platform/outputs"), reverse=True):
        filepath = os.path.join("blog-platform/outputs", filename)
        if filename.endswith(".json") :
            try:
                import json
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                metadata = data.get("metadata", {})
                posts.append(PostMetadata(
                    filename=filename,
                    title=metadata.get("title", filename),
                    slug=metadata.get("slug", ""),
                    primary_keyword=metadata.get("primary_keyword", ""),
                    secondary_keywords=metadata.get("secondary_keywords", []),
                    meta_description=metadata.get("meta_description", ""),
                    featured_image=metadata.get("featured_image"),
                    readability_grade=metadata.get("readability_grade")
                ))
            except Exception:
                continue
        elif filename.endswith(".md"):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                metadata, _ = parse_front_matter(content)
                posts.append(PostMetadata(
                    filename=filename,
                    title=metadata.get("title", filename),
                    slug=metadata.get("slug", ""),
                    primary_keyword=metadata.get("primary_keyword", ""),
                    secondary_keywords=metadata.get("secondary_keywords", []),
                    meta_description=metadata.get("meta_description", ""),
                    featured_image=metadata.get("featured_image"),
                    readability_grade=metadata.get("readability_grade")
                ))
            except Exception:
                continue
    return posts

@app.get("/api/posts/{filename}", response_model=dict)
def get_post_content(filename: str):
    filepath = os.path.join("blog-platform/outputs", filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Blog post file not found.")
        
    if filename.endswith(".json"):
        try:
            import json
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "filename": filename,
                "metadata": data.get("metadata", {}),
                "content": data.get("content", "")
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading JSON file: {str(e)}")
    elif filename.endswith(".md"):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            metadata, body = parse_front_matter(content)
            return {
                "filename": filename,
                "metadata": metadata,
                "content": body
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error reading Markdown file: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format.")

@app.post("/api/generate/db", response_model=dict)
def trigger_db_generation(background_tasks: BackgroundTasks, auto_approve: bool = Query(False)):
    db_item = get_pending_db_topic()
    if not db_item:
        raise HTTPException(status_code=400, detail="No pending topics found in database queue.")
        
    topic_id, topic, custom_instructions, predefined_research, category = db_item
    
    # Check if duplicate in generated file
    if is_topic_generated(topic):
        update_db_topic_status(topic_id, "completed")
        return {"status": "skipped", "message": f"Topic '{topic}' was already generated. Status marked complete."}
        
    # Mark as 'processing' temporarily so it doesn't get picked up twice
    update_db_topic_status(topic_id, "processing")
    
    # Generate unique thread ID for checkpointer
    thread_id = f"db_{topic_id}_{str(uuid.uuid4())[:8]}"
    
    initial_state = {
        "discovery_mode": "db",
        "topic": topic,
        "topic_id": topic_id,
        "custom_instructions": custom_instructions,
        "predefined_research": predefined_research,
        "category": category,
        "auto_approve": auto_approve,
        "revision_count": 0
    }
    
    # Track thread
    active_threads_db[thread_id] = {
        "topic": topic,
        "discovery_mode": "db",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Run graph in background thread pool
    background_tasks.add_task(run_graph_task, initial_state, thread_id)
    
    return {
        "status": "processing",
        "thread_id": thread_id,
        "topic": topic,
        "message": "Graph execution started in the background."
    }

@app.post("/api/generate/manual", response_model=dict)
def trigger_manual_generation(payload: ManualGenerateRequest, background_tasks: BackgroundTasks):
    topic = payload.topic.strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Topic is required.")
        
    if is_topic_generated(topic):
        raise HTTPException(status_code=400, detail="Topic has already been generated recently.")
        
    # Generate unique thread ID
    thread_id = f"manual_{str(uuid.uuid4())[:8]}"
    
    initial_state = {
        "discovery_mode": "manual",
        "topic": topic,
        "custom_instructions": payload.custom_instructions,
        "auto_approve": payload.auto_approve or False,
        "revision_count": 0
    }
    
    # Track thread
    active_threads_db[thread_id] = {
        "topic": topic,
        "discovery_mode": "manual",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Run graph in background thread pool
    background_tasks.add_task(run_graph_task, initial_state, thread_id)
    
    return {
        "status": "processing",
        "thread_id": thread_id,
        "topic": topic,
        "message": "Graph execution started in the background."
    }

# CHECK STATUS OF RUN
@app.get("/api/generate/status/{thread_id}", response_model=dict)
def get_generation_status(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    state = blog_graph.get_state(config)
    
    if not state.values:
        raise HTTPException(status_code=404, detail="Execution thread state not found.")
        
    # If the next node is publish_post and we have a final blog content, we are paused at the interrupt gate
    is_paused = (state.next == ("publish_post",)) and bool(state.values.get("final_blog"))
    
    if is_paused:
        status_str = "paused"
    elif len(state.next) > 0:
        status_str = "processing"
    else:
        status_str = "completed"
    
    return {
        "thread_id": thread_id,
        "status": status_str,
        "topic": state.values.get("topic"),
        "draft_preview": state.values.get("final_blog", state.values.get("draft_blog", "")),
        "image_path": state.values.get("image_path"),
        "seo_metadata": state.values.get("seo_metadata"),
        "advanced_seo": state.values.get("advanced_seo"),
        "saved_filepath": state.values.get("saved_filepath")
    }

# LIST ALL ACTIVE AND PAUSED THREADS
@app.get("/api/generate/active", response_model=List[dict])
def list_active_generations():
    results = []
    for thread_id, meta in list(active_threads_db.items()):
        try:
            config = {"configurable": {"thread_id": thread_id}}
            state = blog_graph.get_state(config)
            if not state.values:
                status = "unknown"
            elif (state.next == ("publish_post",)) and bool(state.values.get("final_blog")):
                status = "paused"
            elif not state.next:
                status = "completed"
            else:
                status = "processing"
            
            topic = state.values.get("topic") or meta.get("topic")
        except Exception:
            status = "error"
            topic = meta.get("topic")
            
        results.append({
            "thread_id": thread_id,
            "topic": topic,
            "discovery_mode": meta.get("discovery_mode"),
            "status": status,
            "created_at": meta.get("created_at")
        })
    results.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return results

# APPROVE/EDIT RESUME GATED STEP
@app.post("/api/generate/approve/{thread_id}", response_model=dict)
def approve_generation(thread_id: str, payload: ApproveRequest, background_tasks: BackgroundTasks):
    config = {"configurable": {"thread_id": thread_id}}
    state = blog_graph.get_state(config)
    
    if not state.values:
        raise HTTPException(status_code=404, detail="Execution thread state not found.")
        
    is_paused = (state.next == ("publish_post",)) and bool(state.values.get("final_blog"))
    if not is_paused:
        if len(state.next) > 0:
            raise HTTPException(status_code=400, detail="Generation is still processing. Please try again once the preview is ready.")
        else:
            return {"status": "completed", "message": "Graph has already completed execution."}
        
    # Check if we received natural language feedback to regenerate parts of the post
    if payload.feedback and payload.feedback.strip():
        blog_graph.update_state(config, {"feedback": payload.feedback.strip()}, as_node="seo_audit")
        print(f"📥 Received user feedback for thread {thread_id}: '{payload.feedback.strip()}'")
        background_tasks.add_task(run_graph_resume_task, thread_id)
        return {
            "status": "regenerating",
            "message": "Feedback received. Regeneration started in the background."
        }

    if not payload.approved:
        # User rejected the draft. Reset database queue item back to pending
        mode = state.values.get("discovery_mode")
        topic_id = state.values.get("topic_id")
        if mode == "db" and topic_id is not None:
            update_db_topic_status(topic_id, "pending")
        return {"status": "rejected", "message": "Publication rejected. DB Queue item status reset."}
        
    # If the user edited content, update the state before resuming
    if payload.edited_content and payload.edited_content.strip():
        blog_graph.update_state(config, {"final_blog": payload.edited_content.strip()}, as_node="seo_audit")
        print(f"📝 Applied user copy edits to state checkpointer for thread: {thread_id}")
        
    # Resume the graph execution in background task
    background_tasks.add_task(run_graph_resume_task, thread_id)
    
    return {
        "status": "resumed",
        "message": "Approval processed. Publication resuming in background."
    }

# CONFIG MANAGEMENT ENDPOINTS
@app.get("/api/config/mode", response_model=dict)
def get_discovery_mode():
    import config
    return {
        "discovery_mode": config.DISCOVERY_MODE,
        "auto_approve": config.SCHEDULER_AUTO_APPROVE
    }

@app.post("/api/config/mode", response_model=dict)
def update_discovery_mode(payload: DiscoveryModeUpdateRequest):
    import config
    mode = payload.discovery_mode.lower().strip()
    if mode not in ["manual", "trend", "trends", "news", "db"]:
        raise HTTPException(status_code=400, detail="Invalid discovery mode. Choose manual, trends, news, or db")
    
    # Map trends to trend
    if mode == "trends":
        mode = "trend"
        
    config.DISCOVERY_MODE = mode
    os.environ["DISCOVERY_MODE"] = mode
    
    if payload.auto_approve is not None:
        config.SCHEDULER_AUTO_APPROVE = payload.auto_approve
        os.environ["SCHEDULER_AUTO_APPROVE"] = str(payload.auto_approve)
        
    update_env_config(mode, config.SCHEDULER_AUTO_APPROVE)
    print(f"⚙️ Config: Updated active Discovery Mode to {mode.upper()} and Scheduler Auto-Approve to {config.SCHEDULER_AUTO_APPROVE}")
    return {
        "discovery_mode": mode,
        "auto_approve": config.SCHEDULER_AUTO_APPROVE,
        "message": "Discovery configurations updated and persisted successfully."
    }
