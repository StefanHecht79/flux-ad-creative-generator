# Ad Creative Generator

A Streamlit demo that turns one product photo and a short campaign brief into four advertising creatives:

- Instagram: 1:1
- Story: 9:16
- Web banner: 16:9
- LinkedIn: 1.91:1

> Northpine is a fictional brand created for this demo.

**Demo video:** _link to be added_ <!-- TODO: replace with the video URL -->

It is intended for marketing teams, creative agencies, account teams, and product marketers who want to move quickly from one product asset to a coordinated channel set.

## Model choice

This demo uses **FLUX 3.1 Image** in `quality` mode at approximately 1 MP output. It was chosen because the application needs reference-image consistency, exact aspect ratios, and structured ad composition. The BFL API supports up to ten reference images, masks, and bounding boxes, while the quality mode is intended for typography, fine detail, and multi-reference consistency.

`FLUX.2 [pro]` remains an excellent production default for stable image editing and generation. Its fixed endpoint is the better choice when cross-run reproducibility and workflow stability are important. FLUX 3.1 offers more current control features for layouts and local edits. FLUX 3.1 is therefore a strong demo and creative-iteration model, while FLUX.2 [pro] is often the stronger production baseline when pinned behavior and repeatability matter most.

The user can change this choice later if a production review prioritizes snapshot reproducibility over the latest layout controls.

## Brand ambassador use case

Upload a portrait of the brand ambassador under **Picture 2** to create lifestyle motifs in which that person holds or uses the product, for example for a creator partnership, a founder-led campaign or a regional ambassador. A second, optional upper-body photo of the same person adds body build and proportions; it goes into **Picture 3**. The product photo goes into **Picture 1**. Without person photos the app behaves as before and creates product-only creatives.

The app sends the photos as multi-reference input in a fixed order:

| Reference | Content | Taken from this photo |
|---|---|---|
| image 1 | Product photo | Shape, packaging, logo, label, material, color |
| image 2 | Portrait | Face, skin tone, apparent age, eye color, hairstyle |
| image 3 (optional) | Upper-body photo | Body build and proportions |

A fixed reference prompt block in `app.py` (`AMBASSADOR_REFERENCES`, or `AMBASSADOR_REFERENCES_WITH_BODY` with the upper-body photo) is used for all four formats. Clothing, pose and setting follow the campaign brief.

For good results:

- Portrait: sharp, evenly lit, one person, face unobstructed.
- Upper-body photo: same person, head to waist or hips, front view, arms visible, no bulky clothing that hides the build.
- Describe the situation in the brief, for example: "Morning commute, holding the bottle on a train platform, relaxed and confident."
- Compare every output with all source photos. A prompt cannot guarantee that a face or label is reproduced exactly, and each format is generated separately.

Before using a real person:

- Get written consent that covers AI-generated imagery, the channels, the markets and the duration.
- The photos are uploaded to BFL. Check the applicable data protection requirements, such as GDPR.
- Label the results as AI-generated where law or platform rules require it, and do not imply endorsements the person has not given.

## Architecture

```text
Streamlit browser UI
        |
        v
Product image + optional person images + campaign brief
        |
        v
BFL API: POST /v1/flux-3.1-image
        |
        v
Polling: GET polling_url until Ready
        |
        v
Download generated JPEG + show model, cost and duration
        |
        v
Gallery + individual image download + ZIP
```

The API key is read only from `BFL_API_KEY` in a local `.env` file. Generated images are downloaded immediately by the Python app because BFL delivery URLs are temporary.

## Cost example

According to the checked BFL release pricing, 1 MP FLUX 3.1 Image quality generation is $0.030 per image. With the 25% promotion active through December 31, 2026, the effective launch price is $0.0225 per image.

Example for four formats:

| Item | Calculation | Estimated cost |
|---|---:|---:|
| One creative | 1 × $0.0225 | $0.0225 |
| Four-format campaign | 4 × $0.0225 | $0.09 |
| Ten campaign variants | 40 × $0.0225 | $0.90 |
| Twenty campaign variants | 80 × $0.0225 | $1.80 |

Prices can vary by actual resolution tier and promotional period. The app displays the settled cost returned by BFL when available and enforces a $2.00 session limit in code.

A classic photoshoot has additional costs for studio rental, photographer, stylist, retouching, models or product handling, and repeated reshoots. As an illustration, a $3,000 shoot producing four selected final views is roughly $750 per format before variant or localization work. The API campaign above costs about $0.09 for four generated views. This is not a like-for-like quality comparison, but it shows the value of rapid concepting and localization.

## API vs. own installation

| Topic | Managed API | Own installation |
|---|---|---|
| Latency | BFL infrastructure; network and queue latency | Hardware under your control; startup and queue also apply |
| Cost | Pay per generated image, no GPU inventory | Hardware, power, maintenance and engineering time |
| Scalability | Global queue and managed capacity | Capacity is fixed and must be designed by the team |
| Privacy | Upload leaves the machine and is subject to BFL terms and region availability | Product assets stay on controlled infrastructure |
| Licensing | API terms apply; commercial rights depend on account and legal terms | Open-weight self-hosting license and commercial license rules apply |
| Operations | Minimal setup; key and usage management | Model updates, GPUs, security, monitoring and upgrades |

Use the managed API for fast demos and variable demand. Consider on-premises deployment for repeatable high volume, data residency requirements, strict confidentiality, or when a commercially licensed open model is operationally cheaper at scale.

## Key business tradeoffs

- A reference photo improves product recognition, but it cannot by itself guarantee perfect logo or packaging fidelity. Human quality control remains necessary.
- Text, labels and brand marks should be reviewed for legal and visual accuracy.
- API generation is ideal for concept exploration, rapid variant creation and regional localization.
- A traditional shoot remains valuable for hero photography, complex physical products and brand-defining campaigns.
- Identity consistency is a prompt and workflow constraint, not a complete legal or brand-governance system.

## Setup on Windows

Requirements: Python 3.11 or newer and Git.

```powershell
cd c:\flux-demo
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Create an API key in the BFL dashboard, then edit `.env`:

```text
BFL_API_KEY=your_real_key_here
```

Start Streamlit:

```powershell
streamlit run app.py
```

Open the local URL printed in the terminal, usually `http://localhost:8501`.

## GitHub upload

Initialize and upload the repository:

```powershell
git init
git add .
git commit -m "Initial commit: Ad Creative Generator"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Before the push, confirm `.env` is ignored and never appears in `git status`.

## Record a 60-second Windows video

1. Open the app and prepare a product photo, short prompt and quiet screen area.
2. Press `Windows + Alt + R` to start recording with the Xbox Game Bar.
3. Demonstrate upload, brief entry, generation, gallery and one download.
4. Keep the video around 60 seconds: 5 seconds context, 15 seconds setup, 30 seconds generation/results, 10 seconds value summary.
5. Press `Windows + Alt + R` again to stop.
6. Find the clip under `Videos\Captures` and trim it in Clipchamp or the Photos app if needed.

## Recorded demo narrative

"This app helps marketing teams turn one product photo into coordinated ad assets across Instagram, Stories, web and LinkedIn. It sends the photo and brief to FLUX 3.1 Image, polls the asynchronous task, and keeps product identity consistent through a reference-driven prompt. The business value is faster concepting, channel adaptation and variant testing. A four-format campaign can be generated for roughly the API cost shown in the app."

## Sources reviewed

- BFL documentation: https://docs.bfl.ai/
- BFL pricing: https://bfl.ai/pricing
- FLUX 3.1 Image documentation: https://docs.bfl.ml/flux_3_1/flux31_image_overview
- FLUX.2 overview: https://docs.bfl.ml/flux_2/flux2_overview
- API integration: https://docs.bfl.ml/api_integration/integration_guidelines
