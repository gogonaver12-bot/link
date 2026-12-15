## 2. Core Performance Evaluation Frameworks  

### 1. Standard KPIs for Remote Tech Teams  

| KPI | Definition | How to Capture Remotely | Typical Target (Series‑A‑B) |
|-----|------------|--------------------------|----------------------------|
| **Velocity (story points / sprint)** | Amount of work completed per sprint | Pull from Jira/Linear sprint reports; verify that the team is using consistent estimation practices. | 30‑45 pts / 2‑week sprint |
| **Cycle Time** | Time from code commit to production deployment | Use CI/CD logs + deployment tags (e.g., GitHub Actions → production). | ≤ 2 days for critical services |
| **Bug Escape Rate** | % of production bugs discovered post‑release | Track issues labeled “prod‑bug” vs total closed tickets. | < 5 % |
| **Availability / SLA Compliance** | % of time services meet agreed uptime | Pull from monitoring dashboards (Datadog, Grafana). | 99.9 % |
| **Code Review Turnaround** | Avg. time reviewers spend on a PR | PR “first response” and “merge” timestamps. | < 12 h |
| **Team Health Index** | Composite score (e‑NPS, engagement survey, burnout flag) | Quarterly anonymous survey (Google Forms, Culture Amp). | e‑NPS ≥ +10 |
| **Hiring Velocity** | Days from requisition to first day | HRIS timestamps. | ≤ 45 days |

> **Tip:** Export these metrics into a shared Google Sheet and set a “Refresh” trigger (Zapier → Google Sheets) so managers always see the latest numbers without manual digging.

---

### 2. Balanced Scorecard Adapted for Engineering  

| Perspective | Core Question | Example Metrics | Sample Prompt for Review |
|-------------|---------------|----------------|--------------------------|
| **Financial** | How does the team’s output affect the company’s bottom line? | Cost per feature, cloud spend per service | “Explain how the new caching layer reduced monthly cloud spend by $12K.” |
| **Customer** | Are we delivering value that customers notice? | NPS impact, feature adoption rate, support tickets per feature | “What evidence shows that the API version‑2 rollout improved partner NPS by 6 points?” |
| **Internal Process** | How efficient and reliable are our engineering practices? | Cycle time, test coverage, incident MTTR | “Summarize the incident on 03/12: root cause, MTTR, and process change implemented.” |
| **Learning & Growth** | Is the team continuously improving its skills and culture? | Training hours, mentorship pairings, internal tech‑talks | “List two new technical skills you acquired this quarter and how you applied them.” |

**Implementation Steps**  

1. **Define 2‑3 metrics per perspective** that are both measurable and under the team’s control.  
2. **Weight the perspectives** (e.g., 30% Financial, 30% Customer, 20% Process, 20% Growth).  
3. **Add the weighted scores to the overall rating** (see Section 4).  
4. **Review the scorecard quarterly** in the 1‑on‑1 cadence; update metrics as the product evolves.

---

### 3. Goal‑Setting Methods  

#### a. OKR (Objectives & Key Results)  

| Component | Guideline | Template (copy‑paste) |
|-----------|-----------|------------------------|
| **Objective** | Aspirational, 1‑sentence, aligned to company mission | `Objective: Accelerate platform reliability for enterprise customers.` |
| **Key Result 1** | Quantitative, time‑boxed, outcome‑oriented | `KR1: Reduce mean time to recovery (MTTR) from 4 h to ≤ 1 h by Q4.` |
| **Key Result 2** | Same format | `KR2: Increase automated test coverage on core services from 68 % to 85 %.` |
| **Key Result 3** | Same format | `KR3: Achieve 99.95 % uptime for the payments API.` |

**Step‑by‑Step**  

1. **Draft at the team level** (2‑3 objectives per quarter).  
2. **Cascade to individuals** – each engineer selects 1‑2 KRs they will own.  
3. **Check‑in weekly** via Slack reminder: `@manager Please update your KR progress (0‑100%).`  
4. **Score at quarter‑end**: 0–0.6 = 0, 0.61–0.8 = 0.5, 0.81–1.0 = 1.0.

#### b. SMART (Specific, Measurable, Achievable, Relevant, Time‑bound)  

| Element | Question to Ask | Example |
|---------|----------------|----------|
| **Specific** | What exactly will be delivered? | “Refactor the authentication middleware.” |
| **Measurable** | How will success be measured? | “Cut average login latency from 350 ms to < 200 ms.” |
| **Achievable** | Do we have the capacity and resources? | “Team has 2 engineers with JWT expertise.” |
| **Relevant** | Does it support a higher‑level goal? | “Supports the Objective to improve user experience for mobile apps.” |
| **Time‑bound** | When is the deadline? | “Complete by end of Sprint 7 (May 15).” |

**Copy‑Paste SMART Goal Template**  

```
Goal: [Action verb] + [what] + [why] (aligned to Objective X)  
Specific: [detail]  
Measurable: [metric] = [target]  
Achievable: [resource check]  
Relevant: [link to higher‑level goal]  
Time‑bound: [date or sprint]
```

---

### 4. Guidelines for Fair, Data‑Driven Ratings  

1. **Collect Quantitative Evidence First**  
   - Pull the KPI dashboard for the review period.  
   - Highlight any outliers (both positive and negative).  

2. **Add Qualitative Context**  
   - Use the “Impact Narrative” (max 150 words) to explain why numbers moved.  
   - Example:  
     > *“During Q2, the team launched the async processing pipeline, which lowered average request latency by 22 % (from 410 ms to 320 ms). The improvement was driven by the new RabbitMQ consumer design introduced by Jane.”*  

3. **Apply a Consistent Rating Scale**  

| Rating | Description | Numeric Range |
|--------|-------------|---------------|
| **Exceeds Expectations** | Consistently surpasses targets, drives cross‑team impact. | 4.5‑5.0 |
| **Meets Expectations** | Hits agreed‑upon KPIs, solid delivery. | 3.5‑4.4 |
| **Partially Meets** | Achieves some but not all targets; blockers identified. | 2.5‑3.4 |
| **Needs Improvement** | Misses most targets, quality or timeliness concerns. | 1.0‑2.4 |

4. **Calibrate Across the Org**  
   - Run a **Rating Calibration Call** with peer managers.  
   - Share anonymized score distributions; adjust outliers by ±0.5 only after documented justification.  

5. **Document the Decision**  
   - Use the **Rating Justification Template** (copy‑paste below) and store it in the employee’s private folder on Confluence.  

**Rating Justification Template**  

```
Employee: [Name]  
Period: Q[1‑4] 202X  
Overall Rating: [Score] – [Descriptor]

KPIs Achieved:
- Velocity: 42 pts (target 40) → +0.2
- Cycle Time: 1.8 days (target ≤ 2) → +0.1
- Bug Escape: 3 % (target ≤ 5) → +0.1
- Availability: 99.92 % (target 99.9) → +0.1

Balanced Scorecard Highlights:
- Financial: Saved $15K in cloud spend (Weight 30 %) → +0.3
- Customer: Feature adoption ↑ 12 % (Weight 30 %) → +0.3
- Process: MTTR ↓ 30 % (Weight 20 %) → +0.2
- Growth: Completed 2 leadership workshops (Weight 20 %) → +0.2

Qualitative Impact:
[150‑word narrative]

Calibration Note:
[Reason for any adjustment after peer review]
```

---

### 5. Quick‑Start Checklist for a Remote Review Cycle  

- [ ] Export KPI dashboard (last 6 months).  
- [ ] Update Balanced Scorecard metrics in shared sheet.  
- [ ] Verify each engineer’s OKR/KR ownership in Asana.  
- [ ] Send “Self‑Assessment Prompt” (see below) **2 weeks before** the 1‑on‑1.  
- [ ] Conduct 1‑on‑1, fill out Rating Justification Template.  
- [ ] Post‑review calibration call (30 min).  
- [ ] Upload finalized review to HRIS; share copy with employee.  

**Self‑Assessment Prompt (copy‑paste into Slack)**  

```
Hey @<engineer>, please complete your self‑assessment by EOD Friday:

1. List your top 2 OKR key results and the % you achieved.  
2. Highlight one metric where you exceeded expectations and explain why.  
3. Identify one area where you fell short; what support do you need?  
4. Add a 150‑word impact narrative for the quarter.

Thanks!
```

---

### 6. Putting It All Together – Sample Review Flow  

| Day | Activity |
|-----|----------|
| **-14** | Manager exports KPI data, updates scorecard. |
| **-10** | Engineer receives Self‑Assessment Prompt; submits response. |
| **-7** | Manager reviews self‑assessment, adds quantitative notes. |
| **-3** | 1‑on‑1 meeting; fill Rating Justification Template live. |
| **0** | Manager saves template to Confluence, shares with HRIS. |
| **+2** | Calibration call with peer managers; adjust scores if needed. |
| **+5** | Final review posted; employee receives copy and development plan. |

By grounding every rating in objective data, aligning goals with a proven framework (OKR + SMART), and using the engineering‑specific balanced scorecard, remote managers can conduct transparent, repeatable evaluations that drive both individual growth and startup‑level results.
