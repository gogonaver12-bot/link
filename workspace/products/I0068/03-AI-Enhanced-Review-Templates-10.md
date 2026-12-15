## 3. AI‑Enhanced Review Templates (10)

Below are ten ready‑to‑use, AI‑augmented templates that remote engineering managers can drop straight into their quarterly or annual review cycles. Each entry includes a short purpose statement, a step‑by‑step workflow, a quick checklist, and a copy‑paste prompt you can feed to any large‑language model (ChatGPT, Claude, Gemini, etc.) to generate the final content.

---  

### Template #1 – Quarterly Sprint Performance Recap  

**Purpose**  
Summarize a manager’s sprint output, highlight delivery velocity, and surface any blockers that affected the team.

**Workflow**  
1. Pull sprint metrics from your project tool (story points completed, cycle time, PR count).  
2. Export the top 3 completed features and any missed commitments.  
3. Feed the data to the AI prompt below.  
4. Review the generated narrative; add any qualitative notes (e.g., “team morale improved after the retro”).

**Checklist**  
- ☐ Story points completed vs. committed  
- ☐ Cycle time average  
- ☐ Number of PRs merged  
- ☐ Key feature list (≤3)  
- ☐ Missed items + reasons  

**Prompt**  

```
You are an engineering manager. Using the following sprint data, write a concise (150‑200 word) performance recap for my direct report, Alex:

- Completed story points: 78 (committed 80)
- Avg. cycle time: 2.3 days
- PRs merged: 42
- Delivered features: 1) Real‑time dashboard, 2) API throttling, 3) Dark mode toggle
- Missed: Refactor of legacy auth (blocked by third‑party API)

Emphasize impact, any improvement areas, and a positive tone.
```

---  

### Template #2 – Impact vs. Effort Analysis  

**Purpose**  
Show how much value each initiative delivered relative to the effort invested.

**Workflow**  
1. List initiatives with estimated effort (person‑weeks) and measurable impact (e.g., revenue, latency reduction).  
2. Ask the AI to calculate an impact/effort ratio and write a brief commentary.

**Checklist**  
- ☐ Initiative name  
- ☐ Effort (person‑weeks)  
- ☐ Impact metric & value  
- ☐ Ratio (auto‑calc)  

**Prompt**  

```
Create a table that compares effort and impact for the following projects. Then write a 2‑sentence analysis that highlights the highest ROI project.

Project A – Effort: 4 pw, Impact: $120k revenue lift
Project B – Effort: 2 pw, Impact: 15% latency reduction (saved $30k)
Project C – Effort: 6 pw, Impact: 5 new customers ($50k)
```

---  

### Template #3 – Skill‑Gap Identification  

**Purpose**  
Identify technical or soft‑skill gaps and suggest concrete learning actions.

**Workflow**  
1. Pull the engineer’s self‑assessment and peer feedback scores (1‑5).  
2. Input the scores into the AI prompt to generate a gap list and development suggestions.

**Checklist**  
- ☐ Self‑rating (list)  
- ☐ Peer rating (list)  
- ☐ Discrepancy ≥2 points flagged  

**Prompt**  

```
Based on these ratings, list the top three skill gaps for Maya and recommend a specific learning resource (course, book, or internal project) for each.

Self‑ratings: Go (4), System Design (3), Communication (2)
Peer ratings: Go (5), System Design (4), Communication (3)
```

---  

### Template #4 – Peer Feedback Synthesis  

**Purpose**  
Condense multiple peer comments into a balanced narrative.

**Workflow**  
1. Gather up to five short peer comments.  
2. Feed them to the AI to extract themes, strengths, and improvement points.

**Checklist**  
- ☐ ≤5 peer quotes  
- ☐ Identify 2 strengths, 2 growth areas  

**Prompt**  

```
Summarize the following peer feedback for Sam into a single paragraph that highlights strengths and growth areas:

1. "Sam writes clean, well‑documented code."
2. "He often volunteers for on‑call shifts."
3. "Sometimes his estimates are optimistic."
4. "He could involve the UX team earlier."
5. "Great at mentoring junior devs."
```

---  

### Template #5 – Career‑Path Projection  

**Purpose**  
Map the engineer’s current level to next possible roles with required competencies.

**Workflow**  
1. Define the target role (e.g., Staff Engineer, Engineering Manager).  
2. Provide current competencies; ask AI to outline the missing pieces and a timeline.

**Checklist**  
- ☐ Current level & competencies  
- ☐ Target role  
- ☐ Desired timeline (months)  

**Prompt**  

```
I am a senior backend engineer aiming to become a Staff Engineer in 12 months. My current strengths: distributed systems, Go, mentoring. My gaps: architecture vision, cross‑team influence. Produce a month‑by‑month skill roadmap with one concrete action per month.
```

---  

### Template #6 – Remote Collaboration Scorecard  

**Purpose**  
Quantify how well the engineer collaborates in a distributed environment.

**Workflow**  
1. Rate four dimensions (communication clarity, async responsiveness, meeting participation, documentation) on a 1‑5 scale.  
2. Use AI to generate a short summary and improvement tips.

**Checklist**  
- ☐ 4 dimension scores entered  

**Prompt**  

```
Create a 3‑sentence remote collaboration summary for Priya, whose scores are:
- Communication clarity: 4
- Async responsiveness: 3
- Meeting participation: 5
- Documentation: 2
Include one actionable suggestion.
```

---  

### Template #7 – Innovation Contribution Tracker  

**Purpose**  
Capture patents, prototypes, or process improvements contributed during the review period.

**Workflow**  
1. List each innovation with a one‑line description and business impact.  
2. Ask AI to format a bullet list and add a brief “why it matters” paragraph.

**Checklist**  
- ☐ Innovation title  
- ☐ Description (≤1 line)  
- ☐ Impact metric (if any)  

**Prompt**  

```
Format the following innovations into a concise bullet list with a short impact statement for each.

1. “Auto‑scaling cache” – reduced read latency by 30%.
2. “Feature flag framework” – enabled A/B testing for 5 products.
3. “Internal hackathon win: realtime log visualizer”.
```

---  

### Template #8 – Customer Impact Review  

**Purpose**  
Link engineering work to end‑user outcomes.

**Workflow**  
1. Identify any feature or bug fix that directly affected customers.  
2. Pull relevant NPS or support ticket data.  
3. Generate a narrative that ties the technical change to the customer metric.

**Checklist**  
- ☐ Feature/bug description  
- ☐ Customer metric before & after  
- ☐ Quote from a support ticket (optional)  

**Prompt**  

```
Write a 120‑word impact statement for the “search autocomplete” rollout. Before launch, support tickets about “search not returning results” were 45/month; after launch, they dropped to 12/month. Include the metric change and why the engineering work mattered.
```

---  

### Template #9 – Learning & Development Plan  

**Purpose**  
Provide a concrete, time‑boxed plan for up‑skilling.

**Workflow**  
1. Choose 2‑3 target skills.  
2. Define learning resources and a completion deadline.  
3. Use AI to weave these into a short plan.

**Checklist**  
- ☐ Skill name  
- ☐ Resource (course, book, project)  
- ☐ Target date  

**Prompt**  

```
Create a 4‑line L&D plan for Jake to improve his Kubernetes expertise. Use the “Kubernetes Up & Running” book and the “CNCF Certified Kubernetes Administrator” course. Target completion: Sep 30.
```

---  

### Template #10 – End‑of‑Year Summary with AI‑Generated Insights  

**Purpose**  
Wrap up the year with data‑driven highlights and forward‑looking suggestions.

**Workflow**  
1. Export key metrics (velocity, defect rate, on‑call incidents).  
2. Provide a list of major projects.  
3. Run the AI prompt; edit for tone.

**Checklist**  
- ☐ Yearly velocity trend  
- ☐ Defect rate trend  
- ☐ On‑call incidents count  
- ☐ 3 flagship projects  

**Prompt**  

```
Using the data below, write a 250‑word end‑of‑year summary for my direct report, Lina.

Metrics:
- Velocity: Q1 78, Q2 85, Q3 82, Q4 90 story points
- Defect rate: 4.2% → 2.9% (down 31%)
- On‑call incidents: 12 total, 3 critical

Projects:
1. Microservice migration (saved $150k)
2. Real‑time analytics pipeline (enabled 2 new product lines)
3. Security overhaul (passed external audit)

Highlight achievements, the trend improvements, and two growth recommendations.
```

---  

## How to Deploy These Templates  

1. **Create a shared “Review Docs” folder** in Google Drive or Confluence.  
2. **Copy the markdown** for the relevant template into a new document titled “Quarter X – [Engineer Name]”.  
3. **Paste the prompt** into your LLM interface, replace placeholder data with the engineer’s actual numbers, and generate the text.  
4. **Edit for context** (add any qualitative notes that the AI can’t infer).  
5. **Send the draft** to the engineer at least a week before the 1‑on‑1 so they can prepare feedback.  

### Quick Reference Checklist (All Templates)

- ☐ Pull raw data from tools (Jira, GitHub, Linear, etc.)  
- ☐ Verify numbers (no copy‑paste errors)  
- ☐ Run AI prompt, review output for factual accuracy  
- ☐ Add personal anecdotes or quotes  
- ☐ Share draft 5–7 days prior to meeting  

By using these ten AI‑enhanced templates, remote tech managers can maintain consistency, reduce admin overhead, and deliver data‑rich, actionable reviews that keep high‑performing engineers motivated and aligned with company goals.
