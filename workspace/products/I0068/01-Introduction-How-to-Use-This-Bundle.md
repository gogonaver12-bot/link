## 1. Introduction & How to Use This Bundle  

Welcome to the **AI‑Powered Performance Review & 1‑on‑1 Question Bundle**. It was built for remote engineering managers who need a reliable, repeatable way to run performance conversations and 1‑on‑1s at fast‑growing U.S. tech startups. Below you’ll find a quick‑start guide, a workflow diagram, a checklist, and ready‑to‑copy prompts for each of the 30 templates. Use the bundle as a plug‑and‑play toolkit or adapt the pieces to match your team’s cadence and culture.

---

### What’s Inside  

| Category | # of Templates | Typical Use | Example Prompt |
|----------|----------------|-------------|----------------|
| **Quarterly Review** | 6 | Formal performance evaluation (self‑review, manager review, calibration) | “Summarize Alex’s impact on the payment‑service project this quarter, focusing on shipped features, code quality metrics, and stakeholder feedback.” |
| **Monthly 1‑on‑1** | 8 | Ongoing coaching, roadblocks, career aspirations | “Generate three open‑ended questions to explore Maya’s interest in moving toward a staff‑engineer track.” |
| **Project Retrospective** | 4 | Post‑mortem of a sprint or release | “List five data‑driven insights from the recent API latency incident, including root‑cause metrics and mitigation steps.” |
| **Skill‑Gap Mapping** | 3 | Identify technical and soft‑skill gaps | “Create a competency matrix for a junior backend engineer, rating each skill on a 1‑5 scale and recommending next‑step resources.” |
| **Recognition & Rewards** | 3 | Draft concise praise notes or bonus justifications | “Write a short acknowledgment email for Priya’s leadership during the on‑call rotation that reduced MTTR by 20%.” |
| **Exit Interview** | 2 | Capture knowledge transfer and sentiment | “Outline three probing questions to uncover why a senior dev is leaving and what could have been done differently.” |
| **AI‑Assist Utilities** | 4 | Prompt libraries for the AI assistant (e.g., ChatGPT, Claude) | “Prompt: ‘Summarize the last three 1‑on‑1 notes for each direct report and highlight recurring themes.’” |

All templates are stored as **Markdown files** and **Google Docs** links in the `templates/` folder, plus a `prompts.txt` file containing copy‑and‑paste ready prompts for your AI model of choice.

---

### Quick‑Start Guide  

1. **Set Up Your AI Assistant**  
   - Choose the model you trust (OpenAI GPT‑4, Anthropic Claude, etc.).  
   - Add the `prompts.txt` file to your prompt library or import it into your internal bot.  

2. **Pick the First Conversation**  
   - For a brand‑new manager, start with a **Monthly 1‑on‑1** template.  
   - Locate the folder `templates/1‑on‑1/monthly/` and open `01‑baseline‑questions.md`.  

3. **Run the Prompt**  
   ```text
   Prompt: "Generate three personalized check‑in questions for [TEAM_MEMBER_NAME] based on their last sprint review and current OKRs."
   ```  
   - Paste the result directly into your meeting agenda.  

4. **Document the Outcome**  
   - Use the accompanying `meeting‑notes.md` template. It includes a table for *Action Items*, *Owner*, and *Due Date*.  

5. **Iterate**  
   - After the meeting, feed the notes back to the AI:  
   ```text
   Prompt: "Summarize today's 1‑on‑1 notes for [TEAM_MEMBER_NAME] and suggest two development actions for next month."
   ```  
   - Add the suggestions to the next agenda.  

6. **Scale to Quarterly Reviews**  
   - When it’s time for a formal review, open `templates/quarterly/02‑review‑structure.md`.  
   - Follow the **three‑phase** workflow: (a) Self‑assessment, (b) Manager synthesis, (c) Calibration summary.  

---

### How the Bundle Fits Into Your Workflow  

| Phase | Frequency | Bundle Asset | Typical Time Investment |
|-------|-----------|--------------|--------------------------|
| **Preparation** | Weekly / Monthly | 1‑on‑1 prompts, skill‑gap matrix | 10‑15 min |
| **Conversation** | Live meeting | Agenda markdown, note‑taking template | 30‑45 min |
| **Post‑Meeting** | Immediately after | AI summarization prompt, action‑item tracker | 5‑10 min |
| **Review** | Quarterly | Review structure, calibration sheet, AI‑generated performance summary | 20‑30 min |
| **Continuous Improvement** | Ongoing | Prompt library updates, feedback loop checklist | 5 min per cycle |

The AI component removes the repetitive writing work, while the human layer adds context, empathy, and final judgment. Think of the AI as a *drafting partner*; you always review and edit before sharing.

---

### Tips for Blending AI Suggestions with Human Judgment  

| Tip | Why It Matters | Practical Step |
|-----|----------------|----------------|
| **Validate Data** | AI can hallucinate metrics. | Cross‑check any numbers against your analytics dashboard before inserting them. |
| **Add Personal Voice** | Employees respond to authenticity. | Replace generic phrases like “great job” with specifics (“Your refactor of the auth middleware cut latency by 12 ms”). |
| **Mind the Tone** | Remote text can be misread. | Read the AI‑generated draft aloud; adjust wording to keep it supportive yet direct. |
| **Keep a “Human‑Only” Section** | Some topics (e.g., compensation) require confidential handling. | Reserve a paragraph at the end of each template for manager‑only notes that never get fed to the AI. |
| **Iterate Prompts** | Prompt wording influences output quality. | Keep a short log of successful vs. poor prompts; refine wording over time. |

---

### Checklist – Deploying Your First 1‑on‑1  

- [ ] AI model credentials are stored securely (environment variable or vault).  
- [ ] `prompts.txt` imported into your prompt library.  
- [ ] Selected team member’s latest sprint report is attached to the AI prompt.  
- [ ] Agenda markdown file opened and populated with AI‑generated questions.  
- [ ] Meeting notes template ready in a shared drive.  
- [ ] Post‑meeting summarization prompt queued.  
- [ ] Action items logged in the team’s task tracker (e.g., Jira, Asana).  

---

### Ready‑to‑Copy Prompts (Examples)  

```markdown
**Prompt 1 – Baseline 1‑on‑1 Questions**
Generate three open‑ended questions for a 1‑on‑1 with [NAME] that align with their current OKRs: 
1. Progress on key results 
2. Roadblocks they’re facing 
3. Professional growth interests

**Prompt 2 – Quarterly Self‑Assessment Summary**
Summarize [NAME]’s self‑assessment for Q2 2024, highlighting:
- Delivered outcomes (link to PRs)
- Measured impact (KPIs, performance metrics)
- Areas for improvement (as stated by the employee)

**Prompt 3 – Calibration Snapshot**
Create a side‑by‑side comparison of the following engineers for calibration: 
| Engineer | Impact Score (1‑5) | Leadership (1‑5) | Growth Potential (1‑5) | Recommended Level |
|----------|-------------------|------------------|------------------------|--------------------|
| ...      | ...               | ...              | ...                    | ...                |
```

Copy any of the above blocks into your AI chat, replace the bracketed placeholders, and you’ll receive a ready‑to‑use snippet in seconds.

---

### Final Thought  

Treat this bundle as a **living system**. The templates give you structure; the AI prompts give you speed; your judgment gives you relevance. By following the quick‑start steps, checking the checklist, and iterating prompts, you can embed high‑quality performance conversations into the rhythm of a remote, high‑velocity engineering team—without the overhead of reinventing the wheel for each manager. Happy managing!
