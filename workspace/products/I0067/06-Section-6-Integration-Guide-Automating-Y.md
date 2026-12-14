## 6. Section 6: Integration Guide — Automating Your CS Workflow with AI  

---

### 1. Why automate your responses?  
- **Speed** – Fraudulent chargeback claims disappear when you reply within minutes.  
- **Consistency** – Every buyer sees the same legally‑sound, psychologically‑framed language.  
- **Scalability** – One solo founder can handle dozens of daily disputes without burning out.

Below is a practical, copy‑and‑paste playbook that lets you feed the 30 pre‑written templates from this book into ChatGPT or Claude, then push the output to Etsy Messages and Shopify Inbox with a single click.

---

## 2. Feeding the Templates into an LLM (ChatGPT / Claude)

| Step | Action | Prompt Example (copy‑ready) |
|------|--------|-----------------------------|
| 1️⃣ | Create a **master prompt** that tells the model what to do. | `You are a seasoned customer‑service specialist for a luxury handmade jewelry brand. Using the attached template “Chargeback – Unauthorized Use of Card”, rewrite it for the following order: Order #{{order_id}}, buyer {{buyer_name}}, item {{product_name}}. Keep the tone professional, include the legal citation, and limit the response to 180 words.` |
| 2️⃣ | Store the master prompt in a **text snippet** (e.g., Notion, Google Docs, or a local .txt file). | — |
| 3️⃣ | When a new dispute arrives, replace the placeholder variables (`{{order_id}}`, `{{buyer_name}}`, etc.) with real data. | `Order #12345, buyer Emily Chen, item “Rose Gold Halo Pendant”` |
| 4️⃣ | Paste the filled‑in line into the LLM interface (ChatGPT “Custom Instructions” or Claude “Prompt” box). | — |
| 5️⃣ | Copy the generated reply and drop it into your platform’s response field. | — |

**Tip:** If you have a paid API key, you can skip manual copy‑pasting. Use a simple Zapier or Make.com webhook that sends the order data to the LLM, receives the text, and writes it back to Etsy/Shopify automatically.

---

## 3. Setting Up Macros & Canned Responses  

### 3.1 Etsy Messages  

1. **Navigate** → *Shop Manager* → *Messages* → *Saved Replies*.  
2. **Create a new reply** and paste the exact text you receive from the LLM (or the original template if you prefer a static version).  
3. **Assign a shortcut** (e.g., `/chargeback‑unauth`).  
4. **Use** the shortcut in any incoming message; Etsy will insert the full reply instantly.

### 3.2 Shopify Inbox  

1. Open **Shopify Admin** → *Inbox* → *Saved replies*.  
2. Click **“Add reply”**, paste your AI‑generated text, and give it a memorable title like **“Chargeback – Unauthorized”**.  
3. Click **“Add shortcut”** and type a short phrase (e.g., `cbu`).  
4. When you’re in a chat, type `cbu` and press **Enter** – the reply pops up ready to send.

### 3.3 Bulk Import (optional)  

Both platforms allow CSV import of saved replies. Export your 30 templates as `template_name, shortcut, body` and import them in one go. This eliminates the repetitive “Create > Paste > Save” cycle.

---

## 4. Emotional Detachment Routine for Solo Founders  

Handling angry buyers can erode your enthusiasm. Follow this 3‑step routine after each **high‑stakes** interaction (chargeback, negative review, or refund demand):

| Step | Action | Why it works |
|------|--------|--------------|
| **A** – **Pause (30 sec)** | Close the conversation window, stand, and take three deep breaths. | Activates the parasympathetic nervous system, preventing an immediate emotional reaction. |
| **B** – **Re‑frame (45 sec)** | Write a one‑sentence note in a journal: “This is a business risk, not a personal attack.” | Shifts the narrative from “I’m being attacked” to “I’m managing risk.” |
| **C** – **Reset (45 sec)** | Switch to a neutral task (e.g., checking inventory) before moving on to the next ticket. | Provides a mental buffer, reducing carry‑over stress. |

Do this **every** time you hit a “danger” template. Over a week you’ll notice a measurable drop in cortisol spikes and decision‑fatigue.

---

## 5. 60‑Second Emergency Response Protocol (Chargeback Threat)

> **Goal:** Have a ready‑to‑send, legally‑sound reply within 60 seconds of receiving a chargeback notice.

| # | Action | Checklist |
|---|--------|-----------|
| **1** | **Identify** the order number, buyer name, and reason code (e.g., “Fraud – Card Not Present”). | ☐ Order ID captured  ☐ Reason code logged |
| **2** | **Open** your AI prompt template “Chargeback – Immediate Reply”. | ☐ Prompt file opened |
| **3** | **Insert** variables into the prompt. | ☐ Order ID  ☐ Buyer name  ☐ Item description |
| **4** | **Generate** response (ChatGPT/Claude). | ☐ Text appears < 15 sec |
| **5** | **Copy** the response and **paste** into the chargeback dispute form (or Etsy/Shopify message). | ☐ Text pasted  ☐ No formatting errors |
| **6** | **Attach** supporting docs (order receipt, shipping proof). | ☐ Files attached |
| **7** | **Send** and **log** the ticket in your spreadsheet (date, ID, outcome). | ☐ Sent  ☐ Logged |

Keep a **single Google Sheet** titled *Chargeback Tracker* with columns: `Date, OrderID, Buyer, Reason, SentAt, Outcome`. Updating it takes < 10 seconds and gives you data for future legal counsel.

---

## 6. Ready‑to‑Use Prompt Library (Copy‑Paste)

Below are three prompts that cover the most common dispute categories. Replace the bracketed placeholders with real data.

### 6.1 Unauthorized Card Use  

```
You are a customer‑service attorney for a high‑end handmade jewelry brand. Write a concise (150‑180 words) reply to a chargeback claim for unauthorized card use. Include:  
- Order #{{order_id}} – {{product_name}}  
- Purchase date: {{purchase_date}}  
- Shipping method & tracking #: {{tracking_number}}  
- Legal citation: 15 U.S.C. § 1669 (or relevant state code)  
- A polite request to provide any proof of fraud on the buyer’s part.  
Maintain a professional tone and end with “We look forward to resolving this promptly.”
```

### 6.2 “Item Not as Described” Refund Request  

```
Act as a seasoned CS specialist for a luxury jewelry studio. Generate a 130‑word response to a buyer who claims the pendant is “different from the photos”. Use the template “Refund – Description Dispute”. Insert:  
- Order #{{order_id}}  
- Product: {{product_name}} – link to original listing {{listing_url}}  
- Include a brief reminder of our 30‑day satisfaction guarantee and request a photo of the received item.  
Stay courteous, avoid apologizing for the design, and suggest a replacement or store credit.
```

### 6.3 Malicious Review Follow‑Up  

```
You are a brand reputation manager. Draft a 120‑word private message to a reviewer who left a 1‑star rating citing “shoddy workmanship”. Use the “Review – Damage Control” script. Insert:  
- Reviewer name {{buyer_name}}  
- Order #{{order_id}}  
- Offer to inspect the item, provide a free polishing service, and ask if they’d consider updating the review after resolution.  
Tone: empathetic, solution‑focused, and legally non‑admitting.
```

---

## 7. Quick Recap Checklist (Paste into Notion or a sticky note)

- [ ] **Templates loaded** into ChatGPT/Claude prompt library.  
- [ ] **Etsy macros** (`/chargeback‑unauth`, `/refund‑desc`) created.  
- [ ] **Shopify shortcuts** (`cbu`, `rdd`) active.  
- [ ] **Emergency protocol** rehearsed (run a test once a week).  
- [ ] **Emotional detachment routine** practiced after every “high‑stress” ticket.  
- [ ] **Chargeback Tracker** spreadsheet up‑to‑date.

When each item is ticked, you’ve turned a reactive, draining process into a **predictable, automated workflow** that protects your revenue and preserves your sanity.  

---  

*End of Section 6.*
