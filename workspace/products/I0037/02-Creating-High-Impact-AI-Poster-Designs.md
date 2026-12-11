## 2. Creating High‑Impact AI Poster Designs  

In this chapter you’ll learn a repeatable workflow that turns a regional vibe into five polished, print‑ready digital posters ready for Etsy. The process is broken into four clear phases:  

1. **Build a Prompt Library** – a set of reusable prompt blocks that capture the look of your target market.  
2. **Generate concepts with Midjourney or DALL·E** – produce several variations quickly.  
3. **Refine for print quality** – upscale, adjust color mode, and clean up edges.  
4. **Export in sellable formats** – PDF for high‑resolution prints and PNG for digital listings.  

Below is a step‑by‑step guide, a ready‑to‑copy prompt template, and a checklist to keep you on track.

---  

### 2.1 Curate a Prompt Library Tailored to Regional Aesthetics  

A “prompt library” is a collection of text snippets that you can mix‑and‑match. It saves you from rewriting long descriptions for each city or neighborhood.

| Prompt Block | Example Content | When to Use |
|--------------|----------------|------------|
| **Location Tag** | `“Seattle waterfront sunrise”` | Any city‑specific landmark or natural feature |
| **Style Modifier** | `“mid‑century modern, muted pastel palette”` | Aligns with the décor trend popular among Airbnb guests in that region |
| **Mood Cue** | `“cozy, inviting, early‑morning light”` | Sets emotional tone |
| **Medium Spec** | `“digital illustration, vector‑style, 4K resolution”` | Informs the AI about the desired output type |
| **Composition Detail** | `“center‑focused lighthouse, negative space on the right”` | Guides layout for easy framing on walls |

**How to assemble:**  
```
[Location Tag], [Style Modifier], [Mood Cue], [Medium Spec], [Composition Detail], --ar 3:2 --v 5
```
The `--ar 3:2` flag tells Midjourney to render a 3:2 aspect ratio (ideal for 12×18‑in prints). Adjust `--v` to the latest version of the engine you are using.

#### Sample Prompt for a Portland‑style Poster  

```
Portland rainy street at dusk, Scandinavian minimalism, cool teal and warm amber accents, tranquil, digital illustration, vector‑style, 4K resolution, narrow alley with bike rack, negative space on the left --ar 3:2 --v 5
```

Store at least five variations for each city: **landmark**, **season**, **local flora**, **cultural icon**, and **abstract pattern**. This gives you a ready pool of concepts to pick from when you need to refresh your Etsy shop.

---  

### 2.2 Use Midjourney / DALL·E to Generate 5 Poster Concepts  

1. **Log in** to your chosen AI platform.  
2. **Paste** the prompt from your library (modify the location tag if needed).  
3. **Run** the job with a **`--q 2`** quality setting for sharper results (Midjourney) or select “HD” in DALL·E.  
4. **Collect** the four generated variations.  

**Tip:** If the AI returns a composition that feels too busy, add a negative prompt such as `“no text, no people”` to keep the focus on scenery.  

**Example workflow (Midjourney):**  

| Step | Action | Result |
|------|--------|--------|
| 1 | `/imagine Portland rainy street at dusk, Scandinavian minimalism, cool teal and warm amber accents, tranquil, digital illustration, vector‑style, 4K resolution, narrow alley with bike rack, negative space on the left --ar 3:2 --v 5 --q 2` | Four images (A‑D) appear. |
| 2 | Review A‑D, note that image **C** has the cleanest negative space. | Select image **C** for refinement. |
| 3 | Upscale **C** with `/upscale C` (or click “U2” in the UI). | 2× higher resolution version. |
| 4 | Repeat for the remaining four concepts (landmark, season, flora, pattern). | Total of five high‑resolution drafts. |

---  

### 2.3 Refine Images for Print Quality  

AI output is usually RGB and optimized for screens. To meet print standards:

1. **Download** the upscaled PNG files.  
2. **Open** in Photoshop (or the free alternative GIMP).  
3. **Resize canvas** to your final print size (e.g., 12×18 in).  
4. **Set resolution** to **300 DPI** (`Image → Image Size`). Ensure “Resample” is set to “Preserve Details 2.0”.  
5. **Convert color mode** to **CMYK** (`Image → Mode → CMYK Color`).  
6. **Apply a subtle sharpening** (`Filter → Sharpen → Unsharp Mask`, Radius 0.5 px, Amount 50%).  
7. **Check margins** – leave at least 0.25 in for bleed.  
8. **Save a master PSD** for future tweaks.  

**Batch Automation (Photoshop):**  
- Create an **Action** that performs steps 3‑7.  
- Use **File → Automate → Batch** to run the action on all five images.  

---  

### 2.4 Export Files in Ready‑to‑Sell Formats  

| Format | Use Case | Export Settings |
|--------|----------|-----------------|
| **PDF (Print‑Ready)** | Physical prints sold as downloadable PDFs | `File → Save As → Photoshop PDF`, **Preset:** “High Quality Print”, **Compression:** None, **Marks and Bleeds:** 0.125 in bleed |
| **PNG (Web)** | Listing thumbnails & digital download option | `File → Export → Export As`, **Resolution:** 300 DPI, **Color Mode:** RGB (Etsy will convert) |
| **JPEG (Optional)** | Quick preview images for social media | `File → Export → Save for Web (Legacy)`, **Quality:** 80, **Progressive:** Yes |

**Folder Structure for One City**  
```
/Portland_Posters/
   /RAW/           (original AI PNGs)
   /EDITED/        (PSD files)
   /EXPORT/
       Portland_Landmark.pdf
       Portland_Season.pdf
       Portland_Flora.pdf
       Portland_Culture.pdf
       Portland_Abstract.pdf
       thumbnails/
           Landmark.png
           Season.png
           …
```

---  

### 2.5 Quick‑Start Checklist  

- [ ] **Prompt Library**: 5 location‑specific blocks saved in a spreadsheet.  
- [ ] **AI Generation**: 5 upscaled images (minimum 2× resolution).  
- [ ] **Print Prep**: Canvas set to final size, 300 DPI, CMYK, 0.25 in margin.  
- [ ] **Sharpen & Bleed**: Unsharp Mask applied, bleed added.  
- [ ] **Export**: PDF (print‑ready) + PNG (listing thumbnail).  
- [ ] **File Naming**: Consistent `City_Concept.pdf` format.  

---  

### 2.6 Copy‑Paste Prompt Template  

```
{Location} {Season or Time of Day}, {Design Style}, {Primary Color Palette}, {Mood}, digital illustration, vector‑style, 4K resolution, {Key Visual Element}, {Composition Note} --ar 3:2 --v 5 --q 2
```

**Replace the brackets** with your own values. Example for a New York summer rooftop garden:

```
New York rooftop garden at golden hour, Art Deco meets tropical, warm gold and emerald, uplifting, digital illustration, vector‑style, 4K resolution, lush potted plants with skyline backdrop, centered focal point, negative space on the right --ar 3:2 --v 5 --q 2
```

Use this template for all five concepts; only the **Location**, **Season/Mood**, and **Key Visual Element** need to change.

---  

By following the steps above you’ll consistently produce high‑impact, regionally resonant posters that look professional on screen and in print, ready to be listed on Etsy without additional back‑and‑forth revisions. The same workflow scales across any U.S. city you choose, letting you build a diverse catalog that matches the aesthetic expectations of Airbnb Superhosts and their guests.
