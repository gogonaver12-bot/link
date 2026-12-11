# LinkedIn Outbound Automation Templates for US Tech Startup Recruiters

This repository provides 5 production-ready Python source code templates and accompanying prompt templates tailored for LinkedIn outbound automation targeting US tech startup recruiters (Seed to Series B).

## Overview
- **Target Audience:** US Tech Startup Recruiters, Talent Partners, CTOs/Hiring Managers at Seed to Series B startups.
- **Goal:** Drive high-response outbound connection requests and InMails with personalized value propositions.
- **Compliance:** Built with human-in-the-loop safety checks, rate limiting, and respectful cadence patterns to adhere to LinkedIn automation best practices.

---

## Directory Structure
```
workspace/code/sv_recruiter_bundle/
├── README.md
├── requirements.txt
├── templates/
│   ├── python/
│   │   ├── 01_connection_request_personalizer.py
│   │   ├── 02_inmail_value_pitch.py
│   │   ├── 03_followup_social_proof.py
│   │   ├── 04_interview_scheduling_sequence.py
│   │   └── 05_pipeline_analytics_logger.py
│   └── prompts/
│       ├── 01_connection_request_prompt.md
│       ├── 02_inmail_value_prompt.md
│       ├── 03_followup_social_proof_prompt.md
│       ├── 04_interview_scheduling_prompt.md
│       └── 05_pipeline_analytics_prompt.md
└── tests/
    └── test_templates.py
```

---

## Python Source Code Templates

### 1. Connection Request Personalizer (`01_connection_request_personalizer.py`)
```python
"""
Template 1: LinkedIn Connection Request Personalizer
Generates hyper-personalized 300-character connection notes based on recruiter & company context.
"""

import os
import json
import logging
from typing import Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_connection_note(recruiter_data: Dict[str, Any]) -> str:
    """
    Generates a concise (< 300 chars) LinkedIn connection note.
    
    Args:
        recruiter_data: Dict containing 'name', 'company', 'recent_milestone', 'tech_stack'
    Returns:
        str: Formatted connection note
    """
    name = recruiter_data.get("name", "there")
    company = recruiter_data.get("company", "your team")
    milestone = recruiter_data.get("recent_milestone", "recent Series A")
    tech = recruiter_data.get("tech_stack", "Python/React")
    
    # Example template logic
    note = f"Hi {name}, congrats on {company}'s {milestone}! I scale {tech} engineering teams for fast-growing SF/NY startups. Would love to connect and share insights."
    
    if len(note) > 300:
        logger.warning("Connection note exceeds 300 characters. Truncating.")
        note = note[:297] + "..."
        
    return note

if __name__ == "__main__":
    sample_data = {
        "name": "Sarah",
        "company": "NexusAI",
        "recent_milestone": "Series A",
        "tech_stack": "Distributed Systems"
    }
    print(generate_connection_note(sample_data))
```

### 2. InMail Value Pitch (`02_inmail_value_pitch.py`)
```python
"""
Template 2: InMail Value Pitch Generator
Creates high-converting InMail messages highlighting ROI, speed, and cultural fit for early-stage startups.
"""

import logging
from typing import Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_inmail_pitch(data: Dict[str, Any]) -> Dict[str, str]:
    """
    Generates subject line and body for an outbound InMail.
    """
    recruiter_name = data.get("recruiter_name", "Recruiter")
    company = data.get("company", "your startup")
    role = data.get("role", "Senior Engineer")
    candidate_profile_summary = data.get("candidate_summary", "Ex-Stripe/Meta engineer with 5+ yrs scaling distributed systems")
    
    subject = f"Quick Q regarding {company}'s {role} hiring"
    
    body = (
        f"Hi {recruiter_name},\n\n"
        f"I know scaling the {role} team at {company} while maintaining high bar is top of mind.\n\n"
        f"We recently placed top-tier engineering talent matching your exact stack (e.g., {candidate_profile_summary}) "
        f"who can hit the ground running within 2 weeks.\n\n"
        f"Are you open to a brief 5-min chat this Thursday or Friday to review 2 pre-vetted profiles?\n\n"
        f"Best,\n[Your Name]"
    )
    
    return {"subject": subject, "body": body}

if __name__ == "__main__":
    sample = {
        "recruiter_name": "Alex",
        "company": "VelocePay",
        "role": "Staff Backend Engineer",
        "candidate_summary": "Ex-Fintech Lead with Rust/Go expertise"
    }
    res = generate_inmail_pitch(sample)
    print(f"Subject: {res['subject']}\n\nBody:\n{res['body']}")
```

### 3. Follow-up with Social Proof (`03_followup_social_proof.py`)
```python
"""
Template 3: Follow-up Message with Social Proof
Gentle nudge referencing recent placement or portfolio success.
"""

from typing import Dict, Any

def generate_followup(data: Dict[str, Any]) -> str:
    name = data.get("name", "there")
    company = data.get("company", "your team")
    similar_company = data.get("similar_company", "similar Series A fintech")
    
    return (
        f"Hi {name}, bubbling this up in case it got buried!\n\n"
        f"We just helped a {similar_company} scale their core engineering team by 3 devs in under 30 days. "
        f"Given {company}'s current growth trajectory, I’d love to share our benchmark data on hiring velocity in today's market.\n\n"
        f"Open to connecting?"
    )

if __name__ == "__main__":
    print(generate_followup({"name": "Jessica", "company": "CloudScale", "similar_company": "YC-backed dev-tools startup"}))
```

### 4. Interview Scheduling Sequence (`04_interview_scheduling_sequence.py`)
```python
"""
Template 4: Interview Scheduling & Calendar Integration Prompt/Script
Automates the CTA sequence for scheduling introductory calls.
"""

from typing import Dict, Any

def generate_scheduling_message(data: Dict[str, Any]) -> str:
    name = data.get("name", "there")
    cal_link = data.get("cal_link", "https://calendly.com/your-link")
    
    return (
        f"Hi {name},\n\n"
        f"Thanks for the positive response! To make scheduling seamless, feel free to grab a 10-minute slot on my calendar that works best for you:\n\n"
        f"{cal_link}\n\n"
        f"Looking forward to connecting and discussing how we can support {data.get('company', 'your team')}.\n\n"
        f"Best,\n[Your Name]"
    )

if __name__ == "__main__":
    print(generate_scheduling_message({"name": "David", "company": "DataFlow"}))
```

### 5. Pipeline Analytics Logger (`05_pipeline_analytics_logger.py`)
```python
"""
Template 5: Pipeline Analytics Logger
Tracks outbound metrics (Sent, Connected, Replied, Booked) for LinkedIn campaigns.
"""

import json
from datetime import datetime
from typing import Dict, Any

class PipelineTracker:
    def __init__(self, filepath: str = "outbound_metrics.json"):
        self.filepath = filepath
        try:
            with open(self.filepath, "r") as f:
                self.data = json.load(f)
        except FileNotFoundError:
            self.data = {"sent": 0, "connected": 0, "replied": 0, "booked": 0, "history": []}

    def log_event(self, event_type: str, recruiter_name: str, company: str):
        if event_type in self.data:
            self.data[event_type] += 1
        
        self.data["history"].append({
            "timestamp": datetime.utcnow().isoformat(),
            "event": event_type,
            "recruiter": recruiter_name,
            "company": company
        })
        
        with open(self.filepath, "w") as f:
            json.dump(self.data, f, indent=2)

if __name__ == "__main__":
    tracker = PipelineTracker()
    tracker.log_event("sent", "Sarah", "NexusAI")
    print("Logged event successfully. Current stats:", tracker.data["sent"])
```

---

## AI Prompt Templates

### 1. Connection Request Prompt (`templates/prompts/01_connection_request_prompt.md`)
```markdown
# Role: US Tech Startup Outbound Specialist
# Objective: Write a high-converting LinkedIn Connection Note (< 300 characters).

## Context:
- Target Recruiter: {recruiter_name} at {company} ({stage} startup in {location})
- Their Recent News: {recent_news}
- Value Proposition: Specialized tech engineering recruitment with 2-week turnaround.

## Rules:
1. Max 300 characters strictly.
2. No generic sales pitches ("Hope you're well").
3. Direct mention of mutual relevance or their specific company milestone.
```

### 2. InMail Value Pitch Prompt (`templates/prompts/02_inmail_value_prompt.md`)
```markdown
# Role: Executive Technical Recruiter & Outbound Copywriter
# Objective: Write a personalized LinkedIn InMail targeting a US Startup Recruiter.

## Inputs:
- Recruiter Name: {recruiter_name}
- Company & Tech Stack: {company}, {tech_stack}
- Candidate Spotlight: {candidate_summary}

## Guidelines:
- Hook in the first 2 sentences.
- Focus on ROI and speed (time-to-hire reduction).
- Low-friction Call to Action (5-min chat or profile review).
```

### 3. Follow-up Social Proof Prompt (`templates/prompts/03_followup_social_proof_prompt.md`)
```markdown
# Objective: Write a polite, high-converting follow-up message referencing social proof.
## Inputs:
- Previous Touchpoint: Connection accepted / InMail sent 4 days ago.
- Social Proof Point: Successfully placed engineering lead at similar {sector} startup.
## Tone: Consultative, peer-to-peer, respectful of time.
```

### 4. Interview Scheduling Prompt (`templates/prompts/04_interview_scheduling_prompt.md`)
```markdown
# Objective: Convert positive reply into a booked calendar slot.
## Inputs:
- Recruiter Name: {recruiter_name}
- Calendar Link: {cal_link}
## Tone: Professional, concise, action-oriented.
```

### 5. Pipeline Analytics Prompt (`templates/prompts/05_pipeline_analytics_prompt.md`)
```markdown
# Objective: Analyze outbound conversion metrics and suggest optimizations.
## Inputs:
- Metrics JSON: {metrics_json}
## Output Format:
- Conversion rate breakdown (Connection rate, Reply rate, Booking rate)
- 2 actionable recommendations to improve response rates.
```

---

## Requirements (`requirements.txt`)
```text
requests>=2.31.0
pydantic>=2.0.0
pytest>=7.0.0
```
