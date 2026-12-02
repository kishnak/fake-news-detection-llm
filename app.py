import os
from flask import Flask, render_template, request, jsonify
import google.generativeai as genai
from groq import Groq
from ddgs import DDGS
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

app = Flask(__name__)

# --- API Keys ---
gemini_api_key = os.getenv("GEMINI_API_KEY")
groq_api_key = os.getenv("GROQ_API_KEY")

if not gemini_api_key:
    print("WARNING: GEMINI_API_KEY not found.")
if not groq_api_key:
    print("WARNING: GROQ_API_KEY not found. Fallback will not work.")

# --- Configure Gemini ---
gemini_model = None
if gemini_api_key:
    try:
        genai.configure(api_key=gemini_api_key)
        # Find a suitable text-capable Flash model (skip TTS/audio/image-only models)
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                name_lower = m.name.lower()
                if 'flash' in name_lower and not any(x in name_lower for x in ('tts', 'audio', 'image', 'robotics')):
                    gemini_model = genai.GenerativeModel(m.name)
                    print(f"Gemini Model: {m.name}")
                    break
        if not gemini_model:
            gemini_model = genai.GenerativeModel('gemini-1.5-flash')
    except Exception as e:
        print(f"Gemini setup error: {e}")

# --- Configure Groq ---
groq_client = None
if groq_api_key:
    groq_client = Groq(api_key=groq_api_key)
    print("Groq Client: Initialized (fallback ready)")

# --- Common Prompt Builder ---
def build_prompt(text, context_str):
    return f"""
    You are an expert Fact-Checking AI. Analyze the following news claim.
    
    Claim: "{text}"
    
    I have performed a live web search and found these results:
    {context_str}
    
    Task:
    1. Determine if the claim is REAL or FAKE based on the search results.
    2. If the user names the wrong person, mark it as FAKE and correct them.
    3. If the search results confirm the event happened to the *exact* person named, it is REAL.
    4. If no results match, use your best judgment.
    
    Output strictly in this JSON format:
    {{
        "prediction": "REAL" or "FAKE",
        "reasoning": "A concise explanation."
    }}
    """

# --- LLM Call with Fallback ---
def call_llm(prompt):
    # Try Gemini first
    if gemini_model:
        try:
            print("Trying Gemini...")
            response = gemini_model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Gemini failed: {e}")
    
    # Fallback to Groq (try configured model, then active production models)
    if groq_client:
        groq_models = []
        env_model = os.getenv("GROQ_MODEL", "").strip()
        if env_model:
            groq_models.append(env_model)
        for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"):
            if m not in groq_models:
                groq_models.append(m)

        last_err = None
        for model_name in groq_models:
            try:
                print(f"Falling back to Groq ({model_name})...")
                chat_completion = groq_client.chat.completions.create(
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    model=model_name,
                )
                return chat_completion.choices[0].message.content.strip()
            except Exception as e:
                print(f"Groq ({model_name}) failed: {e}")
                last_err = e
        raise last_err
    
    raise Exception("No LLM available. Please configure GEMINI_API_KEY or GROQ_API_KEY.")

# --- Routes ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    print(f"Analyzing: {text}")
    
    # 1. Search Web (DuckDuckGo) with SafeSearch enabled
    sources = []
    blocked_domains = ['pornhub', 'xvideos', 'xnxx', 'xhamster', 'redtube', 'youporn', 'tube8', 'brazzers', 'bangbros', 'onlyfans']
    try:
        print("Searching DuckDuckGo (SafeSearch: On)...")
        with DDGS() as ddgs:
            results = list(ddgs.text(text, max_results=5, safesearch='on'))
        
        for r in results:
            url = r.get('href', '#')
            if any(blocked in url.lower() for blocked in blocked_domains):
                continue
            sources.append({
                'title': r.get('title', 'Source'), 
                'url': url, 
                'desc': r.get('body', '')
            })
    except Exception as e:
        print(f"Search failed: {e}")

    # 2. Build prompt and call LLM
    context_str = "\n".join([f"- {s['title']}: {s['desc']} ({s['url']})" for s in sources])
    prompt = build_prompt(text, context_str)
    
    try:
        response_text = call_llm(prompt)
        
        # Clean up json if model wraps it in backticks
        if response_text.startswith("```"):
            response_text = response_text.replace("```json", "").replace("```", "")
        
        result_json = json.loads(response_text)
        
        response_data = {
            'prediction': result_json.get('prediction', 'UNKNOWN'),
            'reasoning': result_json.get('reasoning', 'Analysis complete.'),
            'sources': sources
        }
        
        return jsonify(response_data)

    except Exception as e:
        print(f"LLM Error: {e}")
        return jsonify({'error': f'AI analysis failed: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
