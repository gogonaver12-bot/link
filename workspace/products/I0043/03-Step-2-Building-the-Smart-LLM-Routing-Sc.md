## 3. Step 2: Building the Smart LLM Routing Script

Unpredictable LLM API bills usually happen for one reason: your firm is routing every single task—from complex tax code analysis to simple client data extraction—through expensive commercial models like GPT-4o or Claude 3.5 Sonnet. When an API goes down or hits a rate limit, your automated workflows freeze, forcing staff to scramble and burn billable hours.

In this chapter, you will build a production-ready Python routing script. It detects API failures and rate limits in real time, automatically falls back to a local open-source model, and ensures your tax firm’s operations experience zero downtime.

---

### Step 1: Setting Up the Fail-Safe Environment

Before writing code, make sure your environment can handle the fallback logic. You need a primary commercial API (e.g., OpenAI) and a local fallback instance running via Ollama (e.g., Llama 3).

1. Install the required Python packages:
```bash
pip install requests openai pydantic tenacity
```

2. Verify your local Ollama instance is running:
```bash
ollama run llama3
```
*If this responds in your terminal, your local safety net is live.*

---

### Step 2: Writing the Core Routing Script

Create a file named `smart_router.py`. This script wraps your LLM calls in a fail-safe execution block. If the primary API returns a rate limit (`429`), a server error (`5xx`), or times out, the script instantly reroutes the payload to your local model without crashing your application.

```python
import os
import time
import logging
from openai import OpenAI, RateLimitError, APIConnectionError, InternalServerError
import requests

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SmartLLMRouter:
    def __init__(, primary_model="gpt-4o-mini", fallback_model="llama3"):
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        
        # Initialize primary API client (OpenAI)
        self.openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        
        # Local Ollama endpoint
        self.local_url = "http://localhost:11434/api/generate"

    def query_primary(self, prompt: str, system_prompt: str) -> str:
        response = self.openai_client.chat.completions.create(
            model=self.primary_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1
        )
        return response.choices[0].message.content

    def query_local_fallback(self, prompt: str, system_prompt: str) -> str:
        payload = {
            "model": self.fallback_model,
            "prompt": f"System: {system_prompt}\n\nUser: {prompt}",
            "stream": False
        }
        try:
            response = requests.post(self.local_url, json=payload, timeout=30)
            response.raise_for_status()
            return response.json().get("response", "Error parsing local response.")
        except requests.exceptions.RequestException as e:
            logger.error(f"Local fallback failed entirely: {e}")
            raise RuntimeError("Critical Error: Both primary API and local fallback failed.")

    def execute(self, prompt: str, system_prompt: str = "You are a helpful tax firm assistant.") -> dict:
        start_time = time.time()
        
        try:
            logger.info(f"Attempting primary model: {self.primary_model}")
            result = self.query_primary(prompt, system_prompt)
            duration = time.time() - start_time
            return {
                "status": "success",
                "route": "primary",
                "model_used": self.primary_model,
                "response": result,
                "duration_seconds": round(duration, 2)
            }
            
        except (RateLimitError, APIConnectionError, InternalServerError) as e:
            logger.warning(f"Primary API error detected ({type(e).__name__}): {e}. Rerouting to local model...")
            
            try:
                result = self.query_local_fallback(prompt, system_prompt)
                duration = time.time() - start_time
                return {
                    "status": "fallback",
                    "route": "local",
                    "model_used": self.fallback_model,
                    "response": result,
                    "duration_seconds": round(duration, 2)
                }
            except Exception as local_err:
                logger.error(f"Fallback execution failed: {local_err}")
                raise local_err

# --- Quick Test Execution ---
if __name__ == "__main__":
    router = SmartLLMRouter()
    test_prompt = "Summarize the basic IRS rules for home office deductions in 2 sentences."
    
    output = router.execute(prompt=test_prompt)
    print("\n--- Execution Result ---")
    print(f"Route Taken: {output['route'].upper()}")
    print(f"Model Used: {output['model_used']}")
    print(f"Response:\n{output['response']}")
    print(f"Duration: {output['duration_seconds']}s")
```

---

### Step 3: Running End-to-End Simulation Tests

To trust this system in production, you must verify that it handles failures cleanly without human intervention. Follow this simulation checklist to test zero-downtime performance.

#### Simulation Test 1: Intentional Primary API Block (Rate Limit Simulation)
1. Temporarily invalidate your OpenAI API key in your environment variables:
   ```bash
   export OPENAI_API_KEY="sk-invalid-test-key-for-simulation"
   ```
2. Run your `smart_router.py` script.
3. **Expected Output:** The script should catch the authentication/rate limit error within milliseconds, log a warning, switch automatically to Ollama (`llama3`), and return a valid response from your local machine.
4. **Verification:** Check your terminal logs for the `Primary API error detected` warning followed by a successful `fallback` status output.

#### Simulation Test 2: Network Timeout Test
1. Disconnect your computer from the internet (or block outbound HTTPS traffic to OpenAI via your firewall).
2. Run the routing script.
3. **Expected Output:** The script times out on the primary call, triggers the exception handler, routes the prompt locally via localhost, and completes the task.

---

### Department Billing Integration Check

Now that your script handles routing and fallback seamlessly, it needs to log *who* triggered the request so your department billing bot (built in Step 4) can assign costs accurately. 

Add a metadata wrapper to your execution function:

```python
    def execute_with_department(self, prompt: str, department_id: str, system_prompt: str = "You are a tax assistant.") -> dict:
        result = self.execute(prompt, system_prompt)
        
        # Append department tracking for billing logs
        result["department_id"] = department_id
        
        # Calculate pseudo-cost (0 for local, estimated token cost for primary)
        if result["route"] == "primary":
            result["estimated_cost_usd"] = 0.0015 # Example flat rate or dynamic token calculation
        else:
            result["estimated_cost_usd"] = 0.0000 # Local open-source models cost $0 in API fees
            
        return result
```

### Production Checklist Before Moving to Step 3

- [ ] Python script executes without syntax errors.
- [ ] Local Ollama model responds correctly when primary API key is removed.
- [ ] Error logs cleanly distinguish between `primary` and `local` routes.
- [ ] Department tracking tags are attached to the output dictionary.

In the next chapter, you will connect this routing engine directly to a PostgreSQL or lightweight SQLite database to track every cent spent across your firm's departments.
