import os, re, html
from io import BytesIO
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI

# -------------------- App setup --------------------
st.set_page_config(page_title="Clinical Change Tracker (Demo)", layout="wide")
st.title("Clinical Change Tracker (Demo)")
st.warning("Demo only — do NOT paste PHI. Use synthetic or de-identified text.")

API_KEY = st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY", ""))
if not API_KEY:
    st.error("Missing OpenAI API key")
    st.stop()

client = OpenAI(api_key=API_KEY)

# -------------------- UI helpers --------------------
def render_copy_button(text):
    escaped = html.escape(text or "")
    components.html(f"""
    <button onclick="navigator.clipboard.writeText(document.getElementById('copy-src').value)">Copy</button>
    <textarea id="copy-src" style="display:none;">{escaped}</textarea>
    """, height=50)

def render_pdf(text):
    from reportlab.platypus import SimpleDocTemplate, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    story = [Paragraph(line, styles["Normal"]) for line in text.split("\n")]
    doc.build(story)
    return buffer.getvalue()

# -------------------- LLM --------------------
def generate_summary(note, role):
    prompt = f"""
    You are a clinical assistant.

    ROLE: {role}

    Output:
    ## Plan of Care Updates
    - Short actionable bullets for next shift

    ## Medications
    - Key med changes

    ## Orders & Plan
    - New or changed orders

    ## PT/OT
    - Mobility updates

    ## Case Management / Disposition
    - Discharge planning

    ## Role Brief
    - 1-2 sentence summary

    NOTE:
    {note}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
    )

    return response.choices[0].message.content.strip()

# -------------------- UI --------------------
note = st.text_area("Paste note", height=300)

role = st.selectbox("Role", ["Nurse", "PT/OT", "Case Management", "MD"])

if st.button("Run"):
    if not note:
        st.warning("Paste a note first")
    else:
        with st.spinner("Processing..."):
            result = generate_summary(note, role)

        st.subheader("Summary")
        st.markdown(result)

        render_copy_button(result)

        pdf = render_pdf(result)
        st.download_button("Download PDF", pdf, "summary.pdf")