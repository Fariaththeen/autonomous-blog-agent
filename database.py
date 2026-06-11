import sys
import sqlite3
from config import DB_NAME

def init_db(db_name: str = DB_NAME):
    """Initialize the SQLite database tables and seed pending topics if empty."""
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        
        # Create blog queue table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blog_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                instructions TEXT,
                research_context TEXT,
                category TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create observability log table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS observability_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                topic TEXT NOT NULL,
                discovery_mode TEXT NOT NULL,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                estimated_cost REAL NOT NULL
            )
        """)
        
        # Seed sample data if table is empty
        cursor.execute("SELECT COUNT(*) FROM blog_queue")
        if cursor.fetchone()[0] == 0:
            sample_topics = [
                (
                    "The Future of Python Programming in the AI Era",
                    "Focus on Python 3.12+ features, async/await performance improvements, and why Python remains the dominant language for machine learning.",
                    None,
                    "Technology"
                ),
                (
                    "Building Production-Ready AI Agents",
                    "Highlight error handling, prompt tracing, latency management, and memory store implementation. Keep it practical.",
                    None,
                    "Software Architecture"
                ),
                (
                    "How Vector Databases Work",
                    "Provide a clear explanation of high-dimensional embeddings, similarity metrics (cosine, dot product), and indexing algorithms (HNSW).",
                    "Vector databases store numerical representations of data. Standard similarity search algorithms include Cosine Similarity and Dot Product. HNSW is a popular hierarchical graph structure used for fast approximate nearest neighbor search.",
                    "Databases"
                )
            ]
            cursor.executemany("""
                INSERT INTO blog_queue (topic, instructions, research_context, category, status)
                VALUES (?, ?, ?, ?, 'pending')
            """, sample_topics)
            conn.commit()
            print("🗄️  SQLite database initialized and seeded with sample pending topics.")
        conn.close()
    except Exception as e:
        print(f"❌ SQLite database initialization failed: {e}", file=sys.stderr)

def get_pending_db_topic(db_name: str = DB_NAME) -> tuple[int, str, str, str, str] | None:
    """Retrieve the first pending topic from the database queue."""
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, topic, instructions, research_context, category 
            FROM blog_queue 
            WHERE status = 'pending' 
            ORDER BY id ASC 
            LIMIT 1
        """)
        result = cursor.fetchone()
        conn.close()
        return result
    except Exception as e:
        print(f"❌ Error querying database: {e}", file=sys.stderr)
        return None

def update_db_topic_status(topic_id: int, status: str = 'completed', db_name: str = DB_NAME):
    """Update the status of a topic in the queue."""
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE blog_queue 
            SET status = ? 
            WHERE id = ?
        """, (status, topic_id))
        conn.commit()
        conn.close()
        print(f"🗄️  SQLite topic ID {topic_id} status updated to '{status}'.")
    except Exception as e:
        print(f"❌ Error updating database status for ID {topic_id}: {e}", file=sys.stderr)

def log_observability_to_db(topic: str, mode: str, prompt: int, completion: int, total: int, cost: float, db_name: str = DB_NAME):
    """Save token usage and estimated cost statistics to the SQLite observability table."""
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO observability_log (topic, discovery_mode, prompt_tokens, completion_tokens, total_tokens, estimated_cost)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (topic, mode, prompt, completion, total, cost))
        conn.commit()
        conn.close()
        print("🗄️  Observability stats logged to SQLite database table 'observability_log'.")
    except Exception as e:
        print(f"❌ Error logging observability stats to database: {e}", file=sys.stderr)
