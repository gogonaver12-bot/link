## 6. Troubleshooting & Best Practices  

### 1️⃣ Common API & Permission Errors (and how to fix them)  

| Error Message | Likely Cause | Quick Fix |
|---------------|--------------|-----------|
| **`Invalid OAuth token`** | Token expired or revoked. | 1. Re‑authenticate in the Prompt Pack dashboard.<br>2. Click **Refresh Token** → copy new token.<br>3. Paste into the `INSTAGRAM_ACCESS_TOKEN` field of your automation script. |
| **`Insufficient Permissions: reels_publish`** | App not granted the **Instagram Content Publishing** scope. | 1. Open your Facebook Developer app → **Roles > Test Users**.<br>2. Add the bar’s Instagram Business account as a test user.<br>3. Re‑run the permission request URL: `https://api.instagram.com/oauth/authorize?...&scope=instagram_content_publish,instagram_manage_comments`. |
| **`Media Type Not Supported`** | Uploaded video format not accepted (e.g., .avi). | Convert to **MP4 (H.264, 1080×1920, ≤30 s)** using a free converter like HandBrake.<br>`handbrakecli -i input.avi -o output.mp4 --preset="Fast 1080p30"` |
| **`Rate limit exceeded`** | More than 200 reel uploads per hour. | Space out uploads: enable the **Batch Scheduler** in the Prompt Pack and set `interval: 15m`. |

**Step‑by‑step token refresh**  

```bash
# 1. Open terminal
export IG_TOKEN=$(curl -X POST "https://graph.facebook.com/v18.0/oauth/access_token" \
  -d "grant_type=fb_exchange_token" \
  -d "client_id=YOUR_APP_ID" \
  -d "client_secret=YOUR_APP_SECRET" \
  -d "fb_exchange_token=OLD_SHORT_LIVED_TOKEN" | jq -r '.access_token')

# 2. Verify
curl -X GET "https://graph.facebook.com/v18.0/me?access_token=$IG_TOKEN"
```  

If the response shows your bar’s page name, the token is active.

---

### 2️⃣ Maintaining Brand Consistency  

1. **Style Sheet** – Keep a one‑page JSON that the AI reads each time:  

```json
{
  "logo_url": "https://yourbar.com/assets/logo.png",
  "color_palette": ["#2B1B17", "#D4A373", "#FFFFFF"],
  "font": "Oswald, Bold",
  "tone": "warm, cheeky, inviting"
}
```

2. **Prompt Template** – Paste this at the top of every reel request:  

```
[BrandStyle] = {{logo_url}}, {{color_palette}}, {{font}}, {{tone}}.  
Create a 15‑second Reel that showcases tonight’s special ({{special_name}}).  
Overlay the logo in the lower‑right corner, use the primary brand color for text, and end with the call‑to‑action: “Join us tonight! 🍶”.  
```

3. **Checklist before publishing**  

- [ ] Logo appears for at least 2 seconds.  
- [ ] Text color matches primary palette.  
- [ ] Caption uses brand voice (no slang outside the approved list).  
- [ ] Hashtag set includes `#YourBarName` and one location tag.

---

### 3️⃣ Legal Basics – Music & Third‑Party Footage  

| Content Type | What you need | Where to source |
|--------------|---------------|-----------------|
| **Music** | License for commercial use (e.g., royalty‑free or covered by Instagram’s in‑app library). | Epidemic Sound, Artlist, Instagram Sound Stickers. |
| **Stock Video** | Rights for “commercial remix” if you’ll add overlays or cut footage. | Pexels (filter “Free for commercial use”), Storyblocks. |
| **User‑Generated Clips** | Explicit permission (written or DM consent) to repurpose. | Ask customers: “Can we feature your short video in our Reel? Reply ‘YES’.” |

**Copy‑paste consent prompt**  

```
Hey {{username}}! 🎉 Thanks for sharing your night at {{BarName}}. May we repost your short video (≤15 s) in our official Instagram Reel? We’ll tag you and give you a shout‑out. Reply “YES” to confirm.
```

Store each consent reply in a simple Google Sheet (`VideoID | Username | ConsentDate`) for audit purposes.

---

### 4️⃣ Fostering Genuine Community Engagement  

| Tactic | Implementation | Example |
|--------|----------------|---------|
| **Ask‑a‑Question Overlay** | Add a 3‑second text slide: “Which sushi roll should we feature next?” | Use the prompt: `Insert a 3‑second slide with the question in brand font, then fade to today’s special.` |
| **Reply‑to‑Comment Automation** | Set a webhook that triggers a friendly reply when a comment contains “?*”. | `if comment.includes("?") → reply("Great question! We’ll let you know soon.")` |
| **User Spotlight Reel** | Compile the week’s best customer clips into a 30‑second montage. | Prompt: `Create a montage of the top 5 user videos from the past week, include each username as a lower‑third caption.` |
| **Limited‑Time CTA** | Add a countdown sticker for “Happy Hour ends in 2 hrs”. | Prompt snippet: `Overlay a countdown timer set to 2 hours, use red accent from brand palette.` |

**Quick‑copy engagement prompt**  

```
💬 What’s your go‑to drink after work? Drop a comment and we’ll feature the most popular pick in tomorrow’s Reel! #YourBarName
```

---

### 5️⃣ Final Quick‑Reference Checklist  

- [ ] API token refreshed & stored securely.  
- [ ] Required permissions (reels_publish) granted.  
- [ ] Media format: MP4, 1080×1920, ≤30 s.  
- [ ] Brand JSON loaded into every AI call.  
- [ ] Music sourced from licensed library.  
- [ ] All user‑generated clips have written consent.  
- [ ] Caption includes brand voice + location tag.  
- [ ] CTA or question visible for ≥3 seconds.  
- [ ] Post‑publish: monitor comments for at least 30 minutes, reply using the webhook template.  

By following these steps, your automated Reels will stay on‑brand, legally sound, and genuinely interactive—turning every upload into a quiet, 24/7 promotion machine for your izakaya or bar.
