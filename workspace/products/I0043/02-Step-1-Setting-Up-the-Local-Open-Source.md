## 2. Step 1: Setting Up the Local Open-Source LLM Safety Net

When OpenAI pushes out an update, your API bill spikes. When their servers go down during a midday tax filing rush, your client portal freezes. For Enrolled Agents (EAs) and tax firm tech leads, depending 100% on cloud-based LLMs is a financial and operational risk. 

This chapter walks you through building your local safety net. By the end of this step, you will have a local open-source LLM router running Llama 3 and Mistral. This setup acts as a zero-cost fail-safe: if your primary cloud API fails or crosses a strict budget threshold, traffic instantly routes to your local hardware.

---

### Phase 1: Choosing Your Local Stack

To replace paid APIs for basic tasks, you need models capable of handling structured text, basic tax code logic, and email drafting without hallucinating formatting. We use two models:
1. **Llama 3 (8B Instruct):** The primary local workhorse. Excels at following strict instructions and formatting output as JSON.
2. **Mistral (7B Instruct):** The speed backup. Faster token generation, ideal for instant Slack acknowledgement messages.

#### Minimum Hardware Requirements
* **OS:** macOS (Apple Silicon M1/M2/M3 with 16GB+ RAM) or Linux/Windows with an NVIDIA GPU (RTX 3060/4060 or better with 12GB+ VRAM).
* **Storage:** 20GB free SSD space.

---

### Phase 2: Installing and Configuring Ollama

Instead of compiling complex C++ libraries from GitHub, we use **Ollama** to manage, run, and serve local models via a clean API.

1. Download and install Ollama from [ollama.com](https://ollama.com).
2. Open your terminal and pull your local models:

```bash
# Pull the Llama 3 8B model for tax query drafting
ollama run llama3

# In a separate terminal window, pull Mistral for fast Slack alerts
ollama run mistral
```

3. Verify the local server is running by executing a test curl command:

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "llama3",
  "prompt": "Confirm you are online and output JSON: {\"status\": \"ready\"}",
  "stream": false
}'
```

If you receive a JSON response containing `"status": "ready"`, your local infrastructure is active.

---

### Phase 3: Building the Fail-Safe LLM Router Script

Now, we write a Python router script that intercepts outgoing API requests. If your primary cloud API (e.g., OpenAI GPT-4) hits a rate limit, throws a 500 error, or if you toggle `LOCAL_ONLY = True` to save money, the script automatically reroutes the prompt to Ollama.

Create a file named `llm_router.py`:

```python
import os
import requests
from openai import OpenAI

# Configuration
LOCAL_ONLY = False # Set to True to force all traffic to local models
OLLAMA_URL = "http://localhost:11434/api/generate"
PRIMARY_API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-key")

client = OpenAI(api_key=PRIMARY_API_KEY)

def query_local_model(prompt: str, model: str = "llama3") -> str:
    """Routes the prompt to the local Ollama instance."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1 # Low temperature for factual consistency
        }
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        return response.json().get("response", "Error: No response field")
    except requests.exceptions.RequestException as e:
        return f"Local Fallback Failed: {str(e)}"

def smart_route(prompt: str, system_prompt: str = "") -> str:
    """
    Tries the primary cloud API first. 
    Falls back to local Llama 3 if cloud fails or LOCAL_ONLY is True.
    """
    if LOCAL_ONLY:
        print("-> [Router] LOCAL_ONLY mode active. Routing to Llama 3.")
        return query_local_model(prompt, model="llama3")

    try:
        print("-> [Router] Attempting primary cloud API (GPT-4o)...")
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            timeout=10
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"-> [Warning] Cloud API failed ({e}). Falling back to local Llama 3...")
        return query_local_model(prompt, model="llama3")

if __name__ == "__main__":
    # Test the router
    test_prompt = "Summarize the filing deadline rules for a standard S-Corporation in 2 sentences."
    result = smart_route(test_prompt, system_prompt="You are a helpful tax assistant.")
    print("\n--- Final Output ---")
    print(result)
```

---

### Phase 4: Testing Model Response Accuracy for Tax Queries

Local open-source models must be tested for basic tax query handling before deploying them to client-facing workflows. Run the following test harness to evaluate how Llama 3 handles structured data extraction compared to a generic prompt.

Create a file named `test_tax_accuracy.py`:

```python
import json
from llm_router import query_local_model

TAX_TEST_PROMPT = """
You are a strict compliance assistant for a CPA firm. 
Extract the Entity Type, Due Date, and Extension Deadline from the following client message.
Output ONLY valid JSON with keys: "entity_type", "due_date", "extension_deadline".

Client Message: "Hey, we are an LLC taxed as an S-Corp, calendar year. When is our return due?"
"""

def evaluate_model():
    print("Evaluating Llama 3 local accuracy...")
    response = query_local_model(TAX_TEST_PROMPT, model="llama3")
    
    print("\nRaw Output:")
    print(response)
    
    # Validate JSON integrity
    try:
        # Clean potential markdown formatting from local output
        cleaned_json = response.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned_json)
        print("\n[PASS] Output is valid JSON.")
        print(f"Parsed Data: {parsed}")
    except json.JSONDecodeError:
        print("\n[FAIL] Output is NOT valid JSON. Prompt or temperature adjustment needed.")

if __name__ == "__main__":
    evaluate_model()
```

Run the test:
```bash
python test_tax_accuracy.py
```

---

### Step 1 Completion Checklist

Before moving to Step 2, ensure your local environment meets these criteria:

* [ ] Ollama is installed and running as a background service.
* [ ] Llama 3 (8B) and Mistral (7B) are successfully downloaded locally (`ollama list`).
* [ ] `llm_router.py` successfully executes and catches simulated API failures.
* [ ] The accuracy test returns clean, parseable JSON for basic tax queries without throwing syntax errors.

You now have a zero-cost local safety net. In **Step 3**, we will hook this router into your firm's cloud billing system and set up automated department usage tracking via Slack.
