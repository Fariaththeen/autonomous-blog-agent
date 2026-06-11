import sys
import time
import requests
from config import (
    hf_api_key, HF_IMAGE_MODEL, GROQ_UTILITY_MODEL,
    _create_groq_completion_raw, track_groq_usage
)

def generate_image_prompt(topic: str, primary_keyword: str, feedback: str = None) -> str:
    """Generate a descriptive, visually rich text-to-image prompt using the utility LLM."""
    print("🎨 Generating visual prompt for image creation...")
    feedback_str = ""
    if feedback:
        feedback_str = f"\nUser visual feedback override: {feedback}\n"
        
    prompt_instruction = f"""Create a highly detailed, descriptive, and visually compelling text-to-image prompt for the blog post topic: "{topic}".
Primary keyword context: {primary_keyword}
{feedback_str}
The image should be a premium featured banner image.
Provide a description of the style (e.g. realistic, clean digital art, high contrast, clean vector concept, professional studio photography), layout, objects, colors, and atmosphere. Keep it under 60 words. Return only the image prompt text. Do not include any conversational intro/outro or quotes."""
    
    try:
        response = _create_groq_completion_raw(
            model=GROQ_UTILITY_MODEL,
            messages=[
                {"role": "system", "content": "You are a creative visual designer. Output only the prompt."},
                {"role": "user", "content": prompt_instruction}
            ],
            temperature=0.7
        )
        track_groq_usage("Image Prompt Generation", response.usage)
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"⚠️  Image prompt generation failed: {e}. Using fallback prompt.", file=sys.stderr)
        return f"A clean, modern, professional graphic representation of {topic}, high quality, 8k resolution, detailed."

def generate_blog_image(prompt: str, filepath: str) -> bool:
    """Send visual prompt to Hugging Face Inference API and save the image locally."""
    if not hf_api_key:
        print("⚠️ Skipping image generation: HF_API_KEY is not defined.")
        return False
        
    print(f"🎨 Querying Hugging Face Inference API ({HF_IMAGE_MODEL}) for image generation...")
    url = f"https://router.huggingface.co/hf-inference/models/{HF_IMAGE_MODEL}"
    headers = {"Authorization": f"Bearer {hf_api_key}"}
    payload = {"inputs": prompt}
    
    # We attempt up to 5 times in case of loading models
    for attempt in range(5):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            content_type = response.headers.get("content-type", "")
            
            if response.status_code == 200:
                if "image" in content_type:
                    # Save image content to filepath
                    with open(filepath, "wb") as f:
                        f.write(response.content)
                    print(f"🎨 Image successfully generated and saved to: {filepath}")
                    return True
                else:
                    print(f"⚠️ HF response succeeded but did not return an image. Content-Type: {content_type}", file=sys.stderr)
                    return False
            elif response.status_code == 503 or "loading" in response.text.lower():
                # Model is loading, wait and retry
                try:
                    err_data = response.json()
                    est_time = err_data.get("estimated_time", 20)
                except Exception:
                    est_time = 20
                print(f"⏳ Hugging Face model is currently loading. Waiting {est_time} seconds (attempt {attempt+1}/5)...")
                time.sleep(est_time)
            else:
                print(f"⚠️ Hugging Face Inference API failed with code {response.status_code}: {response.text}", file=sys.stderr)
                return False
        except Exception as e:
            print(f"⚠️ Exception occurred during Hugging Face request: {e}", file=sys.stderr)
            return False
            
    print("❌ Failed: Hugging Face model did not load in time.")
    return False
