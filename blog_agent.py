import os
import sys

from publisher import save_blog

def run_blog_agent(topic: str = "", mode: str = None, auto_approve: bool = True):
    """Executes the AI Blog Agent via LangGraph."""
    from blog_graph import blog_graph
    from database import init_db
    from config import DISCOVERY_MODE, usage_tracker
    
    print("=" * 60)
    print("🚀 Autonomous AI Blog Agent (LangGraph Execution Engine)")
    print(f"Discovery Mode: {(mode or DISCOVERY_MODE).upper()}")
    print("=" * 60)
    
    # Initialize DB
    init_db()
    
    # Handle manual topic prompting in CLI if manual mode and no topic is specified
    selected_mode = mode or DISCOVERY_MODE
    if selected_mode == "manual" and not topic:
        topic = input("Enter blog topic/keyword: ").strip()
        if not topic:
            print("❌ Error: Topic is required.")
            return

    # Set up initial state
    initial_state = {
        "discovery_mode": selected_mode,
        "auto_approve": auto_approve,
        "revision_count": 0
    }
    if topic:
        initial_state["topic"] = topic
        
    # Configure the thread checkpointer for state memory
    config = {"configurable": {"thread_id": "cli_run"}}
    
    try:
        # 1. Start or Resume the graph
        # This will run until the end OR until it hits the publish interrupt
        blog_graph.invoke(initial_state, config)
        
        # 2. Check if the graph has paused at an interrupt gate
        state = blog_graph.get_state(config)
        if state.next:
            # Graph is interrupted!
            if state.values.get("auto_approve", False):
                print("🤖 Auto-approving blog post (scheduler / api execution)...")
                # Resume execution by passing None
                blog_graph.invoke(None, config)
                print("🚀 Blog post auto-published successfully!")
            else:
                # Interactive CLI Review Gate
                values = state.values
                blog_topic = values.get("topic")
                final_blog = values.get("final_blog", "")
                seo_metadata = values.get("seo_metadata", {})
                image_path = values.get("image_path")
                
                print("\n" + "=" * 60)
                print("✍️  HUMAN REVIEW GATED PREVIEW:")
                print("=" * 60)
                print(f"Title:           {seo_metadata.get('seo_title', blog_topic)}")
                print(f"Slug:            {seo_metadata.get('slug', '')}")
                print(f"Primary Keyword: {seo_metadata.get('primary_keyword', '')}")
                print(f"Featured Image:  {image_path or 'Not Generated'}")
                print("-" * 60)
                # Print first 1000 characters
                preview_len = min(len(final_blog), 1000)
                print(final_blog[:preview_len] + ("\n... [truncated]" if len(final_blog) > 1000 else ""))
                print("-" * 60)
                
                ans = input("\n📝 Approve and publish this post? [y (yes) / n (no) / e (edit)]: ").strip().lower()
                if ans == 'y':
                    print("👍 Approved. Resuming execution to publish post...")
                    blog_graph.invoke(None, config)
                    print("🚀 Blog post published successfully!")
                elif ans == 'e':
                    print("\nEnter the edited blog text below (type 'END' on a new line when finished):")
                    lines = []
                    while True:
                        try:
                            line = input()
                            if line.strip() == "END":
                                break
                            lines.append(line)
                        except EOFError:
                            break
                    edited_content = "\n".join(lines)
                    if edited_content.strip():
                        # Update the graph state with human edits
                        blog_graph.update_state(config, {"final_blog": edited_content}, as_node="seo_audit")
                        print("👍 Content updated. Resuming execution to publish post...")
                        blog_graph.invoke(None, config)
                        print("🚀 Blog post edited and published successfully!")
                    else:
                        print("⚠️  No edits entered. Aborting publication.")
                else:
                    print("❌ Publication rejected. Graph halted.")
                    
        # Check final metrics from state/usage tracker
        print("=" * 60)
        print("📈 Observability & Usage Report:")
        print("-" * 40)
        print(f"Total Prompt Tokens:     {usage_tracker['prompt_tokens']}")
        print(f"Total Completion Tokens: {usage_tracker['completion_tokens']}")
        print(f"Total Tokens Used:       {usage_tracker['total_tokens']}")
        print(f"Total Estimated Cost:    ${usage_tracker['estimated_cost']:.6f}")
        print("=" * 60 + "\n")
        
    except Exception as e:
        print(f"❌ Graph execution encountered an error: {e}", file=sys.stderr)

if __name__ == "__main__":
    from apscheduler.schedulers.blocking import BlockingScheduler
    
    def scheduled_job():
        """Run daily generation in auto-approve mode."""
        try:
            from config import DISCOVERY_MODE
            run_blog_agent(mode=DISCOVERY_MODE, auto_approve=True)
        except Exception as e:
            print(f"❌ Scheduled job failed: {e}", file=sys.stderr)

    if len(sys.argv) > 1 and sys.argv[1] == "--schedule":
        print("🕐 Starting APScheduler – blog generation will run daily (headless)")
        scheduler = BlockingScheduler()
        # Scheduled at 08:00 (adjust as needed)
        scheduler.add_job(scheduled_job, 'cron', hour=14, minute=1)
        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            print("\n👋 Scheduler stopped.")
    else:
        run_blog_agent()
