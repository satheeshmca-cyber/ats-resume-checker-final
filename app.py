import re
import streamlit as st
from docx import Document
from pypdf import PdfReader

st.set_page_config(page_title="ATS Resume Checker", page_icon="📄", layout="centered")

st.markdown(
    """
    <style>
        @keyframes bgShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        @keyframes glowDrift {
            0% { transform: translate(0px, 0px) scale(1); }
            50% { transform: translate(30px, -22px) scale(1.06); }
            100% { transform: translate(0px, 0px) scale(1); }
        }

        .stApp {
            background: linear-gradient(-45deg, #e8eef9, #dfe9f7, #edf2fb, #d7e4f5);
            background-size: 300% 300%;
            animation: bgShift 18s ease infinite;
            color: #0f172a;
            overflow-x: hidden;
        }

        .stApp::before {
            content: "";
            position: fixed;
            top: -115px;
            right: -115px;
            width: 360px;
            height: 360px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(79, 70, 229, 0.14) 0%, rgba(79, 70, 229, 0) 70%);
            animation: glowDrift 13s ease-in-out infinite;
            pointer-events: none;
            z-index: 0;
        }

        .stApp::after {
            content: "";
            position: fixed;
            bottom: -130px;
            left: -115px;
            width: 400px;
            height: 400px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(2, 132, 199, 0.12) 0%, rgba(2, 132, 199, 0) 70%);
            animation: glowDrift 16s ease-in-out infinite reverse;
            pointer-events: none;
            z-index: 0;
        }

        .block-container {
            position: relative;
            z-index: 1;
            padding-top: 2rem;
        }

        input, textarea, [data-baseweb="select"] > div, [data-testid="stFileUploader"] section {
            background-color: rgba(255, 255, 255, 0.96) !important;
            border-radius: 10px !important;
        }

        .stButton > button {
            background-color: #4338ca;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 0.55rem 1.45rem;
            font-weight: 600;
        }

        .stButton > button:hover {
            background-color: #3730a3;
            color: #ffffff;
        }

        .footer-note {
            margin-top: 3rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(100, 116, 139, 0.35);
            text-align: center;
            color: #475569;
            font-size: 0.85rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "in", "into", "is", "it", "its", "of", "on", "or", "that", "the",
    "their", "them", "they", "this", "to", "was", "were", "will", "with",
    "you", "your", "we", "our", "can", "all", "any", "not", "but", "if",
    "such", "using", "use", "used", "work", "working", "role", "job",
}


def extract_docx_text(file) -> str:
    doc = Document(file)
    lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            row_text = " ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                lines.append(row_text)
    return "\n".join(lines)


def extract_pdf_text(file) -> str:
    reader = PdfReader(file)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(p.strip() for p in pages if p.strip())


def extract_text(file, doc_type: str) -> str:
    ext = doc_type.lower().lstrip(".")
    if ext == "docx":
        return extract_docx_text(file)
    if ext == "pdf":
        return extract_pdf_text(file)
    if ext == "txt":
        return file.getvalue().decode("utf-8", errors="ignore")
    raise ValueError("Unsupported document type.")


def tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-zA-Z0-9+#.-]{2,}", text.lower())
    cleaned = {t.strip(".-") for t in tokens}
    return {t for t in cleaned if len(t) >= 2 and t not in STOPWORDS}


st.title("ATS Resume Checker")

job_title = st.text_input("Job Title", placeholder="e.g., Python Developer")
jd_text = st.text_area("Job Description (JD)", height=180, placeholder="Paste the job description here...")
doc_type = st.selectbox("Document Type", ["docx", "pdf", "txt"])
uploaded_file = st.file_uploader("Upload Document", type=[doc_type])

if st.button("Submit"):
    if not job_title.strip() and not jd_text.strip():
        st.warning("Please enter a job title or paste a job description.")
    elif uploaded_file is None:
        st.warning("Please upload a document.")
    else:
        try:
            resume_text = extract_text(uploaded_file, doc_type)
        except Exception as exc:
            st.error(f"Could not read file: {exc}")
            st.stop()

        resume_tokens = tokenize(resume_text)
        target_tokens = tokenize(f"{job_title}\n{jd_text}")

        if not resume_tokens:
            st.warning("No readable text found in the document.")
        elif not target_tokens:
            st.warning("Please enter readable words in the job title or job description.")
        else:
            matched = sorted(target_tokens & resume_tokens)
            missing = sorted(target_tokens - resume_tokens)
            score = round((len(matched) / len(target_tokens)) * 100)

            st.subheader(f"ATS Score: {score}%")
            st.progress(score / 100)
            if job_title.strip():
                st.write(f"**Job Title:** {job_title.strip()}")
            st.write(f"**Document Type:** {doc_type.upper()}")
            st.write(f"**Matched:** {', '.join(matched) if matched else 'None'}")
            st.write(f"**Missing:** {', '.join(missing) if missing else 'None'}")

st.markdown(
    '<div class="footer-note">ATS Resume Checker</div>',
    unsafe_allow_html=True,
)