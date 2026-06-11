import sqlite3
from database import init_db
from config import DB_NAME

def seed_new_test_topics():
    # Initialize DB (creates tables and initial seeds if not exists)
    init_db()
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    new_topics = [
        (
            "Fine-Tuning vs RAG: When to Use Which",
            "Explain the key differences between updating LLM weights (fine-tuning) and injecting dynamic context (RAG). Discuss cost, latency, setup complexity, and factual accuracy.",
            None,
            "Artificial Intelligence"
        ),
        (
            "Understanding LangGraph's Memory Checkpointers",
            "Deep dive into how state memory checkpointers enable human-in-the-loop validation, time travel, and state persistence across session boundaries in complex agent loops.",
            None,
            "Software Engineering"
        ),
        (
            "The Power of Parallel Node Execution in AI Workflows",
            "Analyze how running nodes in parallel (e.g., generating visual assets while performing SEO audits) speeds up pipeline execution without sacrificing reliability.",
            None,
            "System Architecture"
        ),
        (
            "Scaling Vector Indexing with HNSW",
            "Provide a developer-friendly conceptual overview of Hierarchical Navigable Small World (HNSW) graphs and why they are efficient for vector similarity search.",
            None,
            "Data Infrastructure"
        )
    ]
    
    print("🚀 Seeding database queue with new pending test topics...")
    cursor.executemany("""
        INSERT INTO blog_queue (topic, instructions, research_context, category, status)
        VALUES (?, ?, ?, ?, 'pending')
    """, new_topics)
    conn.commit()
    
    # Print the current queue status
    cursor.execute("SELECT id, topic, category, status FROM blog_queue ORDER BY id DESC LIMIT 5")
    rows = cursor.fetchall()
    print("\n📋 Current Queue Preview (Latest 5 items):")
    for r in rows:
        print(f"  • ID: {r[0]} | Topic: '{r[1]}' | Category: {r[2]} | Status: {r[3]}")
        
    conn.close()
    print("\n✅ Seeding complete! You can now test the agent using the 'db' discovery mode.")

if __name__ == "__main__":
    seed_new_test_topics()
