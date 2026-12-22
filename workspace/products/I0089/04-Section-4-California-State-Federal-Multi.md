## 4. Section 4: California State & Federal Multi-Agency Cross-Audits (21-30)

California solo practitioners know the nightmare: an IRS audit rarely stays contained to federal income tax. The moment an IRS adjustment drops, the Franchise Tax Board (FTB) is watching. If the audit touches payroll or independent contractors, the Employment Development Department (EDD) quickly follows. 

Managing multi-agency cross-audits manually drains billable hours. You waste time cross-referencing federal Form 4549 with California Form 4600, drafting separate responses for state agencies, and arguing reasonable cause under differing state and federal standards. 

This section provides 10 plug-and-play AI prompts and templates (Prompts 21–30) designed to handle FTB reconciliations, EDD worker classification audits, and formal penalty abatements in minutes, not hours.

---

### Part 1: Reconciling Federal Adjustments with FTB Notices (Prompts 21–25)

When the IRS adjusts a client’s return, federal law requires the taxpayer to report the change to the FTB within six months under California Revenue and Taxation Code (R&TC) Section 18622. Failing to do so keeps the statute of limitations open indefinitely.

#### Prompt 21: Federal-to-State Federal Audit Adjustment Reconciler
*Use this prompt to feed the IRS Revenue Agent Report (RAR) and generate a California-specific reconciliation schedule.*

> **Prompt:** "Act as a California tax expert and CPA. I am a solo practitioner handling a federal audit adjustment for a California client. Below is the summary of the IRS Form 4549 adjustments. Reconcile these federal changes with California tax law, identifying which items require an FTB report under R&TC Section 18622 and highlighting any differences in California treatment (e.g., depreciation differences, NOL limits, or credits). 
> 
> Here are the IRS adjustment details:
> [Insert IRS adjustments, e.g., disallowance of Schedule C travel expenses, adjustment to depreciation under Section 179, and Schedule E rental loss limitations]
> 
> Output the result as a clear, client-ready summary table showing:
> 1. Federal Adjustment Line Item
> 2. Dollar Amount
> 3. California Treatment Difference (if any)
> 4. Estimated FTB Tax Impact"

#### Prompt 22: FTB Notice of Proposed Assessment (NPA) Response
*Use this when the FTB automatically issues an NPA based on the federal audit without accounting for California-specific modifications.*

> **Prompt:** "Act as a California tax resolution specialist. Draft a formal response letter to the Franchise Tax Board (FTB) regarding a Notice of Proposed Assessment (NPA) resulting from a federal audit. 
> 
> Client Name: [Client Name]
> FTB Notice Number: [Notice Number]
> Tax Year(s): [Tax Years]
> Federal Audit Changes: [Briefly describe federal changes]
> California Modification: [Explain why the FTB's automatic calculation is incorrect under California law, e.g., California did not conform to federal bonus depreciation rules for the specific tax year]
> 
> Tone: Professional, concise, and legally grounded. Include placeholders for supporting documentation attachments."

#### Prompt 23: California Statute of Limitations Defense for Late-Reported Federal Changes
*Use when the IRS adjustment is old, but the FTB is attempting to assess tax outside the normal 4-year statute because the federal change was reported late.*

> **Prompt:** "Act as a California tax attorney. Draft a legal protest letter to the FTB arguing that the statute of limitations has expired for assessing additional tax based on a federal audit adjustment. 
> 
> Details:
> - Date IRS audit concluded: [Date]
> - Date taxpayer notified FTB: [Date]
> - Date FTB issued current NPA: [Date]
> 
> Cite relevant California R&TC statutes regarding the statute of limitations for federal adjustments and argue why the FTB's assessment is untimely if it exceeds the statutory window following proper or constructive notification."

#### Prompt 24: Pass-Through Entity (PTE) Audit Cascading Adjustments
*Use when an IRS audit on a partnership or S-corporation triggers adjustments for California resident and nonresident individual partners.*

> **Prompt:** "Act as a California pass-through entity tax expert. An IRS audit of a multi-member California LLC resulted in ordinary business income adjustments. Draft a template notification letter and adjustment tracking schedule for the individual members, detailing how they must amend their California Form 540 or 540NR returns, and calculating the impact on their California PTE tax credits."

#### Prompt 25: FTB Pay-Under-Protest Claim Formulation
*Use when the FTB demands immediate payment during an ongoing dispute, and the client needs to sue for a refund in California Superior Court.*

> **Prompt:** "Act as a California tax litigator. Draft a formal 'Payment Under Protest' transmittal letter to the FTB pursuant to California R&TC Section 19382. 
> 
> Details:
> - Taxpayer: [Name/Entity]
> - Tax Years: [Years]
> - Amount Paid: [$ Amount]
> - Basis of Dispute: [Briefly state why the FTB assessment is erroneous]
> 
> Ensure the letter explicitly preserves the taxpayer's right to file a refund suit in California court if the administrative claim is denied."

---

### Part 2: Handling EDD Worker Classification Audits (Prompts 26–28)

California's Employment Development Department (EDD) is notoriously aggressive on worker misclassification under AB 5 and the ABC test. When the IRS audits a sole proprietor or small business and looks at independent contractors (Form 1099s), an EDD audit often follows.

#### Prompt 26: Pre-EDD Audit Document Request Checklist Generator
*Use this prompt to prepare your client for an EDD audit by organizing records around the AB 5 ABC test.*

> **Prompt:** "Act as a California payroll tax auditor. Generate a comprehensive document request checklist for a California sole proprietor facing an EDD audit regarding independent contractor classifications. Structure the checklist strictly around California's AB 5 ABC test requirements:
> - Part A: Free from control and direction.
> - Part B: Performed outside the usual course of the hiring entity's business.
> - Part C: Customarily engaged in an independently established trade, occupation, or business.
> 
> Format as a bulleted checklist ready to send to the client."

#### Prompt 27: ABC Test Defense Position Paper for EDD
*Use this prompt to draft the core legal argument proving that a specific worker classification complies with California law.*

> **Prompt:** "Act as an expert in California employment and tax law. Draft a formal position paper to submit to the EDD auditor defending the classification of a worker as an independent contractor rather than an employee.
> 
> Facts:
> - Hiring Entity Business: [e.g., Graphic Design Agency]
> - Worker Services Provided: [e.g., Specialized 3D Modeling]
> - Application of Prong A (Control): [Explain how the worker sets their own hours, works remotely, uses their own equipment]
> - Application of Prong B (Usual Course of Business): [Explain why this service is outside the core business of the hiring entity]
> - Application of Prong C (Independent Business): [Explain that the worker has an LLC, a website, and multiple other clients]
> 
> Tone: Formal, assertive, and structured for an EDD tax auditor."

#### Prompt 28: EDD Section 1755.3 Petition for Assessment Redetermination
*Use this when the EDD issues a Notice of Assessment and you need to formally appeal within the 30-day statutory window.*

> **Prompt:** "Act as a California payroll tax representative. Draft a formal Petition for Reassessment to the California Unemployment Insurance Appeals Board (CUIAB) in response to an EDD Notice of Assessment for worker misclassification. 
> 
> Details:
> - Petitioner: [Business Name]
> - Assessment Amount: [$ Total]
> - Audit Period: [Dates]
> - Primary Grounds for Contest: [Insert specific errors, such as misapplication of the ABC test, failure to grant relief under Section 2113, or incorrect wage base calculations]
> 
> Follow standard CUIAB protest formatting requirements."

---

### Part 3: Drafting Formal Penalty Abatement Requests (Prompts 29–30)

Once the underlying tax, state adjustment, or employment tax liability is settled, penalties often remain. California and the IRS have different standards for penalty relief.

#### Prompt 29: IRS First-Time Abatement (FTA) & Reasonable Cause Letter
*Use this to wipe out Failure to File and Failure to Pay penalties at the federal level.*

> **Prompt:** "Act as an IRS tax resolution specialist. Draft a formal penalty abatement request letter to the IRS for a client. 
> 
> Details:
> - Taxpayer: [Name/SSN]
> - Tax Year(s): [Year]
> - Penalties Assessed: [Failure to File, Failure to Pay]
> - Basis for Relief: Combine First-Time Abatement (FTA) criteria (clean compliance history for the prior 3 tax years) with a secondary Reasonable Cause argument based on [Insert Reason, e.g., severe illness, localized natural disaster, or reliance on erroneous advice from a competent tax advisor].
> 
> Tone: Professional, respectful, and legally sound."

#### Prompt 30: FTB Reasonable Cause Penalty Abatement Request
*Note: The FTB does NOT offer a "First-Time Abatement" program. You must establish Reasonable Cause under California R&TC Section 19132.*

> **Prompt:** "Act as a California tax practitioner. Draft a formal penalty abatement request letter to the Franchise Tax Board (FTB) for a client seeking relief from late-filing and late-payment penalties. 
> 
> Details:
> - Taxpayer: [Name]
> - FTB Notice/Assessment Date: [Date]
> - Penalties to Abate: [List penalties]
> - California Legal Standard: Remind the FTB that California requires 'reasonable cause' (defined as the exercise of ordinary business care and prudence). 
> - Facts establishing reasonable cause: [Insert detailed narrative of the client's circumstances, e.g., death of a key bookkeeper, sudden computer system crash destroying records, or reliance on timely mailed returns delayed by postal issues].
> 
> Emphasize that lack of willful neglect supports the abatement."

---

### Multi-Agency Cross-Audit Execution Checklist

1. **Map the Cascade:** When an IRS notice arrives, immediately check if the state filing is impacted. Set a calendar alert for the 6-month R&TC 18622 deadline.
2. **Never Copy-Paste Federal to State:** Remember that California has distinct rules for bonus depreciation, NOLs, and credits. Run Prompt 21 before responding to the FTB.
3. **Isolate Employment Taxes Early:** If an IRS audit includes 1099 reviews, audit the contractor files against the ABC test (Prompts 26–27) *before* the EDD initiates a separate inquiry.
4. **Separate Penalty Standards:** Use FTA for the IRS when eligible; always use the "ordinary business care and prudence" standard for the FTB (Prompt 30).
