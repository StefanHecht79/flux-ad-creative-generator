import base64
import io
import os
import re
import time
import zipfile
import json
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image, ImageOps

load_dotenv(override=True)

API_BASE = "https://api.bfl.ai"
IMAGE_ENDPOINT = f"{API_BASE}/v1/flux-3.1-image"
MODEL = "FLUX 3.1 Image"
MODE = "quality"
MAX_SESSION_USD = 2.00
ESTIMATED_CREDIT_USD = 0.0225

FORMATS = {
    "Instagram 1:1": {"width": 1024, "height": 1024},
    "Story 9:16": {"width": 1080, "height": 1920},
    "Web Banner 16:9": {"width": 1600, "height": 900},
    "LinkedIn 1.91:1": {"width": 1910, "height": 1000},
}

FORMAT_SCENES = {
    "Instagram 1:1": "close-up, presenting the tablet directly to camera",
    "Story 9:16": "standing, full upper body, walking through the office",
    "Web Banner 16:9": "wide shot, presenting to a small client team at a table, large screen with ad visuals in the background",
    "LinkedIn 1.91:1": "seated at a desk, laptop open, relaxed smile, looking at camera",
}

st.set_page_config(page_title="Ad Creative Generator", page_icon="B", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {
  --background:#141414;
  --card:#1f1f1f;
  --card-hover:#242424;
  --text:#f2f2f2;
  --muted:#a0a0a0;
  --line:#333333;
  --accent:#62d69a;
  --accent-text:#101813;
}
html, body, [class*="css"] { font-family: "Inter", sans-serif; }
.stApp { background: var(--background); color: var(--text); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] {
  background: #191919;
  border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 2rem; }
.block-container { max-width: 1240px; padding: 2.25rem 3rem 3rem; }
.app-header { margin-bottom: 1.25rem; }
.app-header h1 { margin: 0; font-size: 2rem; line-height: 1.15; font-weight: 700; letter-spacing: 0; }
.app-header p { margin: .55rem 0 0; color: var(--muted); font-size: .96rem; }
.summary-bar {
  display:flex; align-items:center; justify-content:space-between;
  gap:1rem; min-height:68px; padding:.8rem 1rem; margin-bottom:1.25rem;
  background:var(--card); border:1px solid var(--line); border-radius:8px;
}
.summary-label { color:var(--muted); font-size:.78rem; text-transform:uppercase; }
.summary-value { color:var(--text); font-size:1.22rem; font-weight:700; }
.summary-meta { color:var(--muted); font-size:.78rem; text-align:right; }
.section-heading { color:var(--text); font-size:1.05rem; font-weight:600; margin:.15rem 0 .8rem; }
.format-card {
  height:100%; border:1px solid var(--line); border-radius:8px;
  background:var(--card); padding:.65rem; overflow:hidden;
}
.format-card:hover { background:var(--card-hover); }
.format-name { color:var(--text); font-weight:650; font-size:.88rem; margin:.7rem .15rem .25rem; }
.format-meta { color:var(--muted); font-size:.76rem; line-height:1.5; margin:0 .15rem .55rem; }
.scene-note { color:var(--muted); font-size:.72rem; line-height:1.45; margin:.45rem .15rem .55rem; }
.scene-note strong { color:var(--text); font-weight:600; }
.empty-gallery { border:1px dashed var(--line); border-radius:8px; min-height:260px; display:grid; place-items:center; color:var(--muted); background:var(--card); }
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color:var(--text); }
label, .stTextInput label, .stTextArea label, .stFileUploader label { color:var(--text) !important; }
.stTextArea textarea, .stTextInput input {
  background:#181818 !important; color:var(--text) !important;
  border:1px solid var(--line) !important; border-radius:7px !important;
}
.stTextArea textarea::placeholder { color:#858585 !important; }
[data-testid="stFileUploader"] section { background:#181818; border-color:var(--line); }
[data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span { color:var(--muted) !important; }
.stButton > button {
  border-radius:7px; min-height:42px; border:1px solid var(--line);
  background:var(--card); color:var(--text); font-weight:600;
}
.stButton > button[kind="primary"] {
  background:var(--accent); color:var(--accent-text); border-color:var(--accent);
}
.stButton > button[kind="primary"]:hover { background:#75e2a8; border-color:#75e2a8; }
[data-testid="stCaptionContainer"] { color:var(--muted); }
hr { border-color:var(--line); }
</style>
""", unsafe_allow_html=True)

if "spent_usd" not in st.session_state:
    st.session_state.spent_usd = 0.0
if "generated" not in st.session_state:
    st.session_state.generated = []


def encode_image(uploaded_file):
    raw = uploaded_file.getvalue()
    if len(raw) > 20 * 1024 * 1024:
        raise ValueError("The uploaded image exceeds 20 MB.")

    image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    if image.width > 4096 or image.height > 4096:
        image.thumbnail((4096, 4096))

    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return encoded, image


def credits_to_usd(cost_credits):
    if cost_credits is None:
        return ESTIMATED_CREDIT_USD
    return float(cost_credits) * 0.01


def shorten_base64(value):
    """Keep echoed image data from flooding the error output; everything else stays verbatim."""
    if isinstance(value, dict):
        return {key: shorten_base64(item) for key, item in value.items()}
    if isinstance(value, list):
        return [shorten_base64(item) for item in value]
    if isinstance(value, str) and len(value) > 1000 and re.fullmatch(r"[A-Za-z0-9+/=]+", value):
        return f"<base64, {len(value)} characters omitted>"
    return value


def format_api_error(response):
    try:
        rendered = json.dumps(shorten_base64(response.json()), ensure_ascii=False, indent=2)
    except ValueError:
        rendered = response.text or "<empty response body>"

    return (
        f"BFL API error {response.status_code} {response.reason}\n"
        f"URL: {response.url}\n"
        f"Response body:\n{rendered}"
    )


def show_error(exc):
    response = getattr(exc, "response", None)
    details = format_api_error(response) if response is not None else str(exc)
    print(details, flush=True)
    if response is None and isinstance(exc, requests.RequestException):
        # Network errors can carry operating system text in the local language; keep that in the terminal.
        details = f"Could not reach the BFL API ({type(exc).__name__}). Check your connection and try again. The terminal shows the technical details."
    st.error("Generation failed. Details below.")
    st.code(details, language=None, wrap_lines=True)


def submit_generation(prompt, references, format_name):
    dimensions = FORMATS[format_name]
    payload = {
        "prompt": prompt,
        "images": references,
        "width": dimensions["width"],
        "height": dimensions["height"],
        "mode": MODE,
        "output_format": "jpeg",
        "safety_tolerance": 2,
    }
    headers = {
        "x-key": os.environ["BFL_API_KEY"],
        "Content-Type": "application/json",
    }

    print("BFL request JSON:", json.dumps({**payload, "images": ["<base64 reference redacted>"] * len(references)}, ensure_ascii=False, indent=2), flush=True)
    response = requests.post(IMAGE_ENDPOINT, headers=headers, json=payload, timeout=60)
    if not response.ok:
        raise RuntimeError(format_api_error(response))
    return response.json()


def poll_generation(polling_url, started_at):
    headers = {"x-key": os.environ["BFL_API_KEY"]}
    deadline = time.monotonic() + 300

    while time.monotonic() < deadline:
        response = requests.get(polling_url, headers=headers, timeout=60)
        response.raise_for_status()
        result = response.json()
        status = result.get("status")

        if status == "Ready":
            elapsed = time.monotonic() - started_at
            sample_url = result.get("result", {}).get("sample")
            if not sample_url:
                raise RuntimeError("The API returned Ready without a sample URL.")

            image_response = requests.get(sample_url, timeout=120)
            image_response.raise_for_status()
            cost_usd = credits_to_usd(result.get("cost"))
            return image_response.content, elapsed, cost_usd

        if status not in ("Pending", "Reasoning", "Generating"):
            raise RuntimeError(f"Generation failed: {status} - {result}")

        time.sleep(1.0)

    raise TimeoutError("Generation timed out after 5 minutes.")


PRODUCT_REFERENCE = "The product must remain visibly identical to the reference: exact silhouette, packaging, proportions, logo, label, material, surface texture, color, and small details. Do not redesign, rename, or add parts to the product."

# Fixed wording for every format, so all references are described the same way each time.
FACE_TRAITS = "identical face, facial features, face shape, skin tone and skin texture, apparent age, eye color, hairstyle and hair color. Do not beautify, slim, age, rejuvenate, or replace the face. Show exactly one person."

AMBASSADOR_REFERENCES = f"""References: Image 1 is the product. Image 2 is the brand ambassador.
Product (image 1): Use image 1 as the only product reference. {PRODUCT_REFERENCE}
Person (image 2): Use image 2 as the only person reference. The person must remain recognizably the same individual: {FACE_TRAITS}"""

AMBASSADOR_REFERENCES_WITH_BODY = f"""References: Image 1 is the product. Images 2 and 3 show the same person, the brand ambassador.
Product (image 1): Use image 1 as the only product reference. {PRODUCT_REFERENCE}
Face (image 2): Take the face only from image 2. The person must remain recognizably the same individual: {FACE_TRAITS}
Body (image 3): Take body build and proportions only from image 3: height impression, shoulder width, torso shape, arm length, weight and posture type. Do not slim, enlarge, or idealize the body. Do not take the face from image 3. Clothing, pose and background follow the campaign brief, not image 3."""


def make_prompt(description, format_name, person_photos=0):
    if person_photos:
        references = AMBASSADOR_REFERENCES_WITH_BODY if person_photos == 2 else AMBASSADOR_REFERENCES
        composition = "Lifestyle scene in which the brand ambassador naturally holds or uses the product from image 1, in the way this kind of product is really used. Realistic hands, grip, scale, lighting and shadows. Face clearly visible and in focus. The complete product is inside the frame, and hands do not hide its logo or label."
        consistency = "Match the same premium lighting, color palette, and brand mood across all four formats. Neither the product nor the person's identity may change between formats."
    else:
        references = f"Product and reference: Use image 1 as the only product reference. {PRODUCT_REFERENCE}"
        composition = "Keep the product unmistakably recognizable and fully visible in the foreground or hero position. Preserve natural shadows and realistic scale. The complete product must fit inside the frame."
        consistency = "Match the same premium lighting, color palette, product angle, and brand mood across all four formats. The product must not change between formats."

    return f"""Create a polished commercial advertising campaign image for {format_name}.

{references}

Campaign brief: {description}

Format scene: {FORMAT_SCENES[format_name]}

Composition: {composition} Leave clean, uncluttered space for a concise English campaign headline. No invented product claims.

Consistency: {consistency} The person in this format must keep the exact same face, face shape, facial features, skin tone, skin texture, hairstyle, hair color, apparent age, eye color, clothing, and overall body appearance as every other format. If a person is present, change only the pose and setting required by this format. Do not alter the person's identity or clothing branding.

Output: One finished ad creative with no UI chrome, no mockup border, no watermarks, and no extra duplicate products. Render the headline exactly as described by the campaign brief; if no headline is supplied, use no text.
""".strip()


def zip_outputs(items):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, item in enumerate(items, start=1):
            name = f"{index:02d}_{item['name'].lower().replace(' ', '_').replace(':','')}.jpg"
            archive.writestr(name, item["bytes"])
    buffer.seek(0)
    return buffer.getvalue()


st.markdown("""
<div class="app-header">
  <h1>Ad Creative Generator</h1>
  <p>One product photo, optionally with a brand ambassador → four on-brand ad formats, powered by FLUX</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### Campaign brief")
    def picture_upload(label, helper):
        st.markdown(f"**{label}**")
        st.caption(helper)
        return st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")

    uploaded = picture_upload("Picture 1", "Product photo")
    portrait = picture_upload("Picture 2", "Person – face portrait (optional)")
    body = picture_upload("Picture 3", "Person – upper body, for realistic proportions (optional)")
    if body and not portrait:
        st.info("Without Picture 2, the face is taken from Picture 3.")
    if portrait or body:
        st.caption("Person photos are sent to BFL. Use them only with the person's consent.")
    description = st.text_area(
        "Product, audience and tone",
        placeholder="Example: A matte-black reusable bottle for urban commuters. Modern, premium and practical. Headline: Carry less. Go further.",
        height=170,
    )

    st.markdown("<div class='summary-label'>Model</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='summary-value' style='font-size:.9rem'>{MODEL} · {MODE}</div>", unsafe_allow_html=True)
    st.markdown("<div class='summary-label' style='margin-top:.8rem'>Formats</div>", unsafe_allow_html=True)
    st.markdown("<div class='summary-meta' style='text-align:left'>1:1 · 9:16 · 16:9 · 1.91:1</div>", unsafe_allow_html=True)

    inputs_missing = not uploaded or not description.strip() or st.session_state.spent_usd >= MAX_SESSION_USD
    test_single = st.button("Test Instagram 1:1 (optional)", use_container_width=True, disabled=inputs_missing)
    generate = st.button("Generate four formats", type="primary", use_container_width=True, disabled=inputs_missing)

campaign_cost = sum(item["cost_usd"] for item in st.session_state.generated)
st.markdown(f"""
<div class="summary-bar">
  <div>
    <div class="summary-label">Campaign total</div>
    <div class="summary-value">${campaign_cost:.4f}</div>
  </div>
  <div class="summary-meta">
    Session spend ${st.session_state.spent_usd:.4f} / ${MAX_SESSION_USD:.2f}<br>
    {MODEL} · {MODE}
  </div>
</div>
""", unsafe_allow_html=True)

main = st.container()
with main:
    st.markdown("<div class='section-heading'>Campaign gallery</div>", unsafe_allow_html=True)

api_key = os.getenv("BFL_API_KEY")
if not api_key:
    st.sidebar.warning("Add BFL_API_KEY to .env before generating images.")

if test_single:
    if not api_key:
        st.stop()

    try:
        references = [encode_image(file)[0] for file in (uploaded, portrait, body) if file]
        progress = st.progress(0, text="Testing Instagram 1:1")
        submitted = submit_generation(make_prompt(description.strip(), "Instagram 1:1", len(references) - 1), references, "Instagram 1:1")
        polling_url = submitted.get("polling_url")
        if not polling_url:
            raise RuntimeError(f"No polling_url returned: {json.dumps(submitted, ensure_ascii=False, indent=2)}")

        started_at = time.monotonic()
        image_bytes, elapsed, cost_usd = poll_generation(polling_url, started_at)
        st.session_state.spent_usd += cost_usd
        st.session_state.generated = [{
            "name": "Instagram 1:1",
            "scene": FORMAT_SCENES["Instagram 1:1"],
            "bytes": image_bytes,
            "elapsed": elapsed,
            "cost_usd": cost_usd,
        }]
        progress.progress(1.0, text="Instagram test complete")
        st.toast("Single-format test passed.")

    except Exception as exc:
        show_error(exc)

if generate:
    if not api_key:
        st.stop()

    try:
        references = [encode_image(file)[0] for file in (uploaded, portrait, body) if file]
        progress = st.progress(0, text="Preparing campaign generation")
        results = []

        for index, (format_name, _) in enumerate(FORMATS.items(), start=1):
            if st.session_state.spent_usd + ESTIMATED_CREDIT_USD > MAX_SESSION_USD:
                st.error("The $2.00 session budget would be exceeded. Generation stopped.")
                break

            progress.progress((index - 1) / len(FORMATS), text=f"Generating {format_name}")
            submitted = submit_generation(make_prompt(description.strip(), format_name, len(references) - 1), references, format_name)
            polling_url = submitted.get("polling_url")
            if not polling_url:
                raise RuntimeError(f"No polling_url returned: {submitted}")

            started_at = time.monotonic()
            image_bytes, elapsed, cost_usd = poll_generation(polling_url, started_at)

            st.session_state.spent_usd += cost_usd
            results.append({
                "name": format_name,
                "scene": FORMAT_SCENES[format_name],
                "bytes": image_bytes,
                "elapsed": elapsed,
                "cost_usd": cost_usd,
            })
            st.session_state.generated = results

            progress.progress(index / len(FORMATS), text=f"Finished {format_name}")

        st.toast(f"Campaign complete. ${st.session_state.spent_usd:.4f} spent.")

    except Exception as exc:
        show_error(exc)

if st.session_state.generated:
    columns = st.columns(2)

    for index, item in enumerate(st.session_state.generated):
        with columns[index % 2]:
            st.markdown('<div class="format-card">', unsafe_allow_html=True)
            st.image(item["bytes"], use_container_width=True)
            st.markdown(f"<div class='format-name'>{item['name']}</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='format-meta'>{MODEL}<br>${item['cost_usd']:.4f} · {item['elapsed']:.1f}s</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div class='scene-note'><strong>Scene</strong><br>{item.get('scene', 'No format-specific scene recorded')}</div>",
                unsafe_allow_html=True,
            )
            st.download_button(
                "Download image",
                data=item["bytes"],
                file_name=f"{item['name'].lower().replace(' ', '_').replace(':','')}.jpg",
                mime="image/jpeg",
                key=f"download_{index}",
                use_container_width=True,
            )
            st.markdown('</div>', unsafe_allow_html=True)

    st.download_button(
        "Download all as ZIP",
        data=zip_outputs(st.session_state.generated),
        file_name="ad_campaign.zip",
        mime="application/zip",
        use_container_width=True,
    )
else:
    st.markdown("<div class='empty-gallery'>Your four generated formats will appear here</div>", unsafe_allow_html=True)
