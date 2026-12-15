## 5. Customizing Templates for Your Team (5)

In a remote‑first environment the raw templates in the bundle are only a starting point. The real impact comes when you tailor the language, data fields, and visual branding to the people you manage. Below is a practical workflow that lets you adapt any of the 30 templates in under an hour, while keeping the process repeatable and auditable.

---

### 1. Adapt the Tone to Engineering Seniority  

| Seniority | Typical Concerns | Language Adjustments | Example Snippet |
|-----------|-----------------|----------------------|-----------------|
| **IC 1‑2 (Junior)** | Skill‑building, clear next steps | Use concrete verbs, “you will learn…”, “complete X by Y”. | “Complete the onboarding checklist for the new CI pipeline by Oct 15 and pair with a senior engineer for code reviews.” |
| **IC 3‑4 (Mid‑level)** | Ownership, impact, career path | Blend data‑driven feedback with growth suggestions. | “Your refactor reduced build time by 12 %. Lead the next optimization sprint and mentor two junior engineers.” |
| **Staff / Principal** | Strategic influence, cross‑team alignment | Emphasize vision, mentorship, and measurable outcomes. | “Define the micro‑service architecture roadmap for Q4 and present a 3‑month ROI model to the leadership team.” |

**Step‑by‑step**  
1. Open the template in Notion or Google Docs.  
2. Locate the “Feedback” section (highlighted in yellow).  
3. Replace generic verbs with the table‑derived verbs that match the direct report’s level.  
4. Save the file with a suffix indicating the seniority (e.g., `Review_JohnDoe_Staff.md`).

---

### 2. Insert Team‑Specific Metrics & OKRs  

Most startups track velocity, deployment frequency, and error rates, but each team may have its own KPI (e.g., “ML model latency ≤ 200 ms”).  

**Checklist for metric insertion**  

- [ ] Pull the latest sprint dashboard (e.g., from Linear or Jira).  
- [ ] Identify 2‑3 quantitative goals directly tied to the team’s OKRs.  
- [ ] Add a **Metrics Summary** table at the top of the template.  

**Sample table (Markdown)**  

```markdown
| Metric                     | Current | Target (Q4) | Owner |
|----------------------------|---------|------------|-------|
| PR cycle time (days)       | 3.2     | ≤ 2.5      | Jane  |
| Production error rate (%) | 0.8     | ≤ 0.5      | Team  |
| Feature flag rollout %     | 70%     | 100%       | Alex  |
```

Copy‑paste the block into any review template, then replace the placeholder values with your team’s latest numbers.

---

### 3. Brand the PDF / Notion Pages for Internal Consistency  

A consistent visual identity makes the documents feel official and reduces cognitive load for readers.

**Branding steps**  

1. **Header** – Insert your company logo (transparent PNG, 120 px height).  
2. **Color palette** – Use the primary brand color for headings (`#0066FF`) and a light gray for table borders (`#F2F2F2`).  
3. **Footer** – Add the line “Confidential – Internal Use Only” and the document version.  

If you use Notion, create a **Template Button** that pre‑populates these elements:

```json
{
  "name": "Create Branded Review",
  "type": "template",
  "template": {
    "title": "Performance Review – {{name}}",
    "icon": "📊",
    "content": [
      {"type":"heading_1","text":"Performance Review – {{name}}"},
      {"type":"image","url":"https://your.cdn/logo.png"},
      {"type":"divider"},
      {"type":"callout","text":"Confidential – Internal Use Only"},
      {"type":"divider"}
    ]
  }
}
```

Just duplicate the button for each new review cycle.

---

### 4. Use AI Prompts to Auto‑Populate Data Fields  

The bundle includes a set of **ChatGPT‑compatible prompts** that pull data from your project management tools via Zapier or native APIs.

**Prompt template (copy‑paste)**  

```
You are an engineering manager at a Silicon Valley startup. Generate a performance summary for {{employee_name}} using the following data:

- Sprint velocity: {{velocity}}
- Deployment frequency: {{deploys_per_week}}
- Recent PR count: {{pr_count}}
- Top three impact metrics: {{metric_1}}, {{metric_2}}, {{metric_3}}

Write in a tone appropriate for a {{seniority}} engineer and keep the output under 150 words.
```

Replace the double‑curly placeholders with Zapier field references (e.g., `{{Zapier.inputData.velocity}}`). Run the prompt in the OpenAI Playground or through an internal Slack bot, then paste the result into the “Narrative Summary” section of the template.

---

### 5. Version Control & Collaborative Editing  

Because remote teams often edit the same document, treat each template like code.

| Tool | Recommended Workflow |
|------|----------------------|
| **GitHub** | Store Markdown files in a private repo. Use branch names like `review/jane-doe/q4-2024`. Pull requests act as a final sign‑off. |
| **Google Docs** | Enable “Suggesting” mode for reviewers. At the end of each cycle, export to PDF and archive with a timestamp. |
| **Notion** | Turn on “Page History” and schedule a weekly backup to a shared drive. |

**Version‑control checklist**  

- [ ] Increment the version number in the footer (`v1.3`).  
- [ ] Tag the commit with the review period (`Q4‑2024`).  
- [ ] Add a short changelog entry (e.g., “Added latency metric for ML team”).  

---

### Quick‑Start Checklist  

| ✅ | Action |
|----|--------|
| 1️⃣ | Choose the appropriate seniority language table and edit the “Feedback” section. |
| 2️⃣ | Pull the latest KPI data and insert the Metrics Summary table. |
| 3️⃣ | Apply branding via the Notion Template Button or PDF header/footer. |
| 4️⃣ | Run the AI prompt with current data to generate the Narrative Summary. |
| 5️⃣ | Commit the file to GitHub (or save a versioned copy in Google Docs). |
| 6️⃣ | Share the final PDF/Notion page with the employee and keep a copy for HR. |

By following this repeatable process you’ll keep each review focused, data‑driven, and aligned with your startup’s culture—without reinventing the wheel for every cycle.
