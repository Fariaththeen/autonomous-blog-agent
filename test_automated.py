import os
import sys
import time
import subprocess
import requests

BASE_URL = "http://127.0.0.1:8002"
PORT = "8002"

def main():
    print("🚀 Starting E2E Automated Verification Test...")
    
    # 1. Start FastAPI server in background
    print(f"📡 Starting FastAPI server on port {PORT}...")
    server_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--port", PORT],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait for server to start
    time.sleep(3)
    
    # Check if server is running
    try:
        res = requests.get(f"{BASE_URL}/")
        print(f"📡 Server status check: {res.json()}")
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
        server_process.terminate()
        return

    thread_id = None
    try:
        # 2. Trigger automated generation
        topic = "Future of Quantum Machine Learning"
        payload = {
            "topic": topic,
            "custom_instructions": "Keep it concise and focus on quantum computing integration with LLMs."
        }
        print(f"✍️ Triggering manual generation for topic: '{topic}'...")
        res = requests.post(f"{BASE_URL}/api/generate/manual", json=payload)
        if res.status_code != 200:
            raise RuntimeError(f"Failed to trigger: {res.text}")
            
        data = res.json()
        thread_id = data["thread_id"]
        print(f"✅ Triggered successfully! Thread ID: {thread_id}")

        # 3. Poll status until review gate is hit
        print("⏳ Polling generation status (research -> plan -> draft -> fact-check)...")
        max_attempts = 120
        status_data = {}
        for attempt in range(max_attempts):
            res = requests.get(f"{BASE_URL}/api/generate/status/{thread_id}")
            if res.status_code != 200:
                raise RuntimeError(f"Status check failed: {res.text}")
                
            status_data = res.json()
            status = status_data["status"]
            print(f"   [Attempt {attempt+1}/{max_attempts}] Status: {status}")
            
            if status == "paused":
                print("🎯 Reached Human Review Gate!")
                break
            time.sleep(5)
        else:
            raise TimeoutError("Timed out waiting for graph to reach approval gate.")

        # 4. Submit approval
        approval_payload = {
            "approved": True,
            "edited_content": ""
        }
        print("👍 Submitting approval to resume publication...")
        res = requests.post(f"{BASE_URL}/api/generate/approve/{thread_id}", json=approval_payload)
        if res.status_code != 200:
            raise RuntimeError(f"Approval failed: {res.text}")
        print(f"✅ Resumed: {res.json()['message']}")

        # 5. Poll status until completed
        print("⏳ Polling status until completion...")
        for attempt in range(60):
            res = requests.get(f"{BASE_URL}/api/generate/status/{thread_id}")
            if res.status_code != 200:
                raise RuntimeError(f"Status check failed: {res.text}")
                
            status_data = res.json()
            status = status_data["status"]
            print(f"   [Attempt {attempt+1}/60] Status: {status}")
            if status == "completed":
                print("🎉 Graph completed successfully!")
                print(f"📂 JSON Filepath: {status_data['saved_filepath']}")
                break
            time.sleep(2)
        else:
            raise TimeoutError("Timed out waiting for graph to complete publication.")

        # 6. Verify static Next.js compilation
        print("\n🏗️ Compiling Next.js application to verify static rendering...")
        build_res = subprocess.run(
            ["npm", "run", "build"],
            cwd="blog-platform",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if build_res.returncode == 0:
            print("✅ Next.js static site compiled successfully with zero errors!")
            print(build_res.stdout.split("Route (app)")[-1])
        else:
            print("❌ Next.js build failed:")
            print(build_res.stderr)
            print(build_res.stdout)

    except Exception as e:
        print(f"❌ Test failed: {e}")
    finally:
        # Clean up the background server process
        print("🧹 Shutting down FastAPI server...")
        server_process.terminate()
        server_process.wait()
        print("🏁 E2E Test Completed.")

if __name__ == "__main__":
    main()
