## 4. Step 3: Department-Level Token Tracking and Cost Allocation

Uncontrolled LLM costs usually come from a single blind spot: nobody knows who spent what. In a tax firm, your W-2 preparation team, Corporate tax group, and Client Advisory Services (CAS) division all use AI tools differently. If you pool all API usage under one master OpenAI or Anthropic account, you will eventually face a massive, unallocated bill with zero visibility into which department caused the spike.

This chapter fixes that. We are building a robust metadata tagging system, a logging script to track consumption down to the user and department level, and hard spending caps that automatically shut down runaway processes. 

---

### 1. Designing the Metadata Tagging System

To track costs by department, every API call must carry specific metadata. We achieve this by injecting custom tracking headers and metadata objects directly into your LLM routing layer.

We define three core departments within the tax firm:
*   `dept_w2`: Individual returns, 1040 processing, W-2/1099 extractions.
*   `dept_corp`: 1120, 1120-S, 1065 returns, K-1 parsing, multi-state corporate allocations.
*   `dept_advisory`: IRS audit defense, tax planning memos, client advisory transcripts.

When a user submits a prompt through your internal UI or Slack bot, the request payload must include user ID, department ID, and client/matter ID.

#### Standard JSON Payload Structure
```json
{
  "model": "gpt-4o",
  "messages": [
    {"role": "system", "content": "You are a tax assistant specializing in IRS Section 179 deductions."},
    {"role": "user", "content": "Calculate the depreciation limits for the corporate client in file #4489."}
  ],
  "user": "usr_sarah_w2",
  "metadata": {
    "department": "dept_w2",
    "client_id": "client_9921",
    "task_type": "return_prep"
  }
}
```

---

### 2. Logging Daily Token Consumption

We need a lightweight logging script that intercepts the API response, extracts token usage (prompt tokens, completion tokens, total tokens), calculates the exact dollar cost based on current provider pricing, and appends the record to a tracking database or CSV file.

Below is a production-ready Python script using the modern OpenAI SDK that handles tracking, cost calculation, and logging.

#### `token_tracker.py` (Copy-Paste Implementation)
```python
import os
from openai import OpenAI
import csv
from datetime import datetime

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# Define pricing per 1M tokens (adjust based on current provider rates)
PRICING = {
    "gpt-4o": {
        "input": 5.00,   # $5.00 per 1M input tokens
        "output": 15.00  # $15.00 per 1M output tokens
    },
    "gpt-4o-mini": {
        "input": 0.15,
        "output": 0.60
    }
}

def calculate_cost(model, prompt_tokens, completion_tokens):
    rates = PRICING.get(model, {"input": 5.00, "output": 15.00})
    cost = (prompt_tokens / 1_000_000 * rates["input"]) + \
           (completion_tokens / 1_000_000 * rates["output"])
    return round(cost, 6)

def log_api_call(user_id, department, model, response):
    usage = response.usage
    prompt_tokens = usage.prompt_tokens
    completion_tokens = usage.completion_tokens
    total_tokens = usage.total_tokens
    
    cost = calculate_cost(model, prompt_tokens, completion_tokens)
    timestamp = datetime.utcnow().isoformat()
    
    log_entry = [
        timestamp,
        user_id,
        department,
        model,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        cost
    ]
    
    # Append to local CSV log (In production, replace with PostgreSQL or Supabase insert)
    file_exists = os.path.isfile('cost_ledger.csv')
    with open('cost_ledger.csv', mode='a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Timestamp", "User ID", "Department", "Model", "Prompt Tokens", "Completion Tokens", "Total Tokens", "Cost USD"])
        writer.writerow(log_entry)
        
    print(f"[LOGGED] Dept: {department} | User: {user_id} | Cost: ${cost}")

# Example execution function
def tracked_completion(user_id, department, model, messages):
    response = client.chat.completions.create(
        model=model,
        messages=messages
    )
    
    # Log usage immediately after response
    log_api_call(user_id, department, model, response)
    
    return response.choices[0].message.content
```

---

### 3. Setting Up Hard Spending Caps

Logging data tells you where money went, but hard caps prevent bankruptcy from a runaway loop or an accidental recursive prompt. We will implement a daily spending threshold per department. If the department hits its cap, the router stops processing further requests and throws an immediate alert to Slack.

#### `budget_enforcer.py`
```python
import pandas as pd
from datetime import datetime

# Define daily caps in USD
DEPARTMENT_CAPS = {
    "dept_w2": 15.00,       # $15/day limit for W-2 team
    "dept_corp": 30.00,     # $30/day limit for Corporate tax team
    "dept_advisory": 20.00  # $20/day limit for Advisory team
}

def check_budget_limit(department):
    if not os.path.isfile('cost_ledger.csv'):
        return True # No ledger yet, allow execution
        
    df = pd.read_csv('cost_ledger.csv')
    
    # Filter for today's logs
    today = datetime.utcnow().strftime('%Y-%m-%d')
    df['Date'] = pd.to_datetime(df['Timestamp']).dt.strftime('%Y-%m-%d')
    today_df = df[df['Date'] == today]
    
    if today_df.empty:
        return True
        
    # Sum costs by department for today
    dept_spending = today_df.groupby('Department')['Cost USD'].sum()
    current_spend = dept_spending.get(department, 0.0)
    max_cap = DEPARTMENT_CAPS.get(department, 10.00)
    
    if current_spend >= max_cap:
        print(f"[ALERT] Department {department} has reached its daily cap of ${max_cap}. Current spend: ${current_spend}")
        return False
        
    return True
```

Integrate this check directly before making any API call in your router:

```python
def safe_llm_call(user_id, department, model, messages):
    if not check_budget_limit(department):
        raise Exception(f"Daily budget exceeded for department: {department}. API requests blocked until midnight UTC.")
    
    return tracked_completion(user_id, department, model, messages)
```

---

### Step 3 Implementation Checklist

- [ ] **Department Tags Assigned:** Every internal user account is mapped to either `dept_w2`, `dept_corp`, or `dept_advisory`.
- [ ] **Logging Script Active:** `token_tracker.py` is integrated into your backend routing function.
- [ ] **Database/CSV Verified:** `cost_ledger.csv` (or your database table) is successfully recording timestamps, user IDs, tokens, and exact USD costs.
- [ ] **Hard Caps Configured:** Daily spending thresholds are hardcoded in `budget_enforcer.py` to block calls automatically upon limit breaches.

In the next chapter, we will connect these logging scripts directly to Slack so your partners receive automated department-level spending summaries without opening a single spreadsheet.
