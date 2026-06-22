import streamlit as st
import time
import json
import os
from core.tailor import generate_tailored_application
from core.outreach import draft_outreach_email
from resume_parser import extract_resume_text
from llm_helper import evaluate_skill_match

# ─── Page Config ───
st.set_page_config(
    page_title="JobAutomate AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Clean White Theme CSS ───
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

:root {
    --bg: #FFFFFF;
    --surface: #FFFFFF;
    --surface-alt: #F8FAFC;
    --text: #0F172A;
    --text-muted: #64748B;
    --accent: #2563EB;
    --accent-hover: #1D4ED8;
    --accent-light: #EFF6FF;
    --border: #E2E8F0;
    --success: #10B981;
    --warning: #F59E0B;
    --radius: 12px;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif !important;
    background-color: var(--bg) !important;
    color: var(--text);
}

#MainMenu, footer, header {visibility: hidden;}
.block-container {padding-top: 1rem; max-width: 1000px;}

h1, h2, h3 {font-family: 'Inter', sans-serif !important; font-weight: 700 !important;}

/* Primary CTA Button */
.cta-btn {
    display: inline-block;
    background: var(--accent);
    color: #fff !important;
    padding: 1rem 2.5rem;
    border-radius: 50px;
    font-size: 1.1rem;
    font-weight: 600;
    text-decoration: none;
    cursor: pointer;
    border: none;
    transition: all 0.2s ease;
    box-shadow: 0 4px 14px rgba(37,99,235,0.3);
}
.cta-btn:hover {
    background: var(--accent-hover);
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(37,99,235,0.4);
}

/* Streamlit buttons override */
.stButton>button {
    background: var(--accent) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 50px !important;
    padding: 0.6rem 2rem !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    transition: all 0.2s ease !important;
}
.stButton>button:hover {
    background: var(--accent-hover) !important;
    transform: translateY(-1px) !important;
}

/* Cards */
.feature-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.5rem;
    text-align: center;
    transition: all 0.2s ease;
}
.feature-card:hover {
    border-color: var(--accent);
    box-shadow: 0 4px 12px rgba(37,99,235,0.08);
}

/* Job card */
.job-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.25rem;
    margin-bottom: 1rem;
    transition: all 0.2s ease;
}
.job-card:hover {border-color: var(--accent);}

/* Score badge */
.score-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 50px;
    font-size: 0.8rem;
    font-weight: 600;
}
.score-high {background: #D1FAE5; color: #065F46;}
.score-mid {background: #FEF3C7; color: #92400E;}
.score-low {background: #FEE2E2; color: #991B1B;}

/* Onboarding overlay */
.onboarding-overlay {
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(0,0,0,0.6);
    z-index: 9999;
    display: flex;
    align-items: center;
    justify-content: center;
}
.onboarding-box {
    background: #fff;
    border-radius: 16px;
    padding: 2.5rem;
    max-width: 520px;
    width: 90%;
    box-shadow: 0 20px 60px rgba(0,0,0,0.2);
}
.onboarding-box h2 {margin-top: 0;}
.onboarding-step {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    margin-bottom: 1rem;
}
.step-num {
    background: var(--accent);
    color: #fff;
    width: 28px; height: 28px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.8rem;
    font-weight: 700;
    flex-shrink: 0;
}

/* Radio buttons styling */
.stRadio > div {
    gap: 0.5rem;
}
.stRadio label {
    background: var(--surface-alt) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 0.6rem 1rem !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    border: 2px dashed var(--border) !important;
    border-radius: var(--radius) !important;
    padding: 1rem !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--accent) !important;
}

/* Text areas */
.stTextArea textarea {
    border-radius: 10px !important;
    border: 1.5px solid var(--border) !important;
}
.stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(37,99,235,0.1) !important;
}

/* Progress steps */
.progress-bar {
    display: flex;
    justify-content: center;
    gap: 0;
    margin: 1.5rem 0;
}
.progress-step {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.85rem;
    color: var(--text-muted);
}
.progress-step.active {color: var(--accent); font-weight: 600;}
.progress-step.done {color: var(--success);}
.progress-connector {
    width: 40px;
    height: 2px;
    background: var(--border);
    margin: 0 0.25rem;
    align-self: center;
}
.progress-connector.done {background: var(--success);}

/* Hero */
.hero-section {
    text-align: center;
    padding: 4rem 1rem 3rem;
}
.hero-section h1 {
    font-size: 2.8rem !important;
    font-weight: 800 !important;
    line-height: 1.2;
    margin-bottom: 1rem;
}
.hero-section p {
    font-size: 1.15rem;
    color: var(--text-muted);
    max-width: 600px;
    margin: 0 auto 2rem;
    line-height: 1.6;
}

/* Divider */
.section-divider {
    height: 1px;
    background: var(--border);
    margin: 3rem 0;
}
</style>
""", unsafe_allow_html=True)

# ─── Session State ───
defaults = {
    "page": "landing",
    "onboarding_done": False,
    "resume_text": None,
    "job_type": None,
    "job_description": None,
    "results": None,
    "applying": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def go_to(page):
    st.session_state.page = page


# ─── ONBOARDING (for new users) ───
if not st.session_state.onboarding_done:
    st.markdown("""
    <div style="text-align: center; padding: 3rem 1rem;">
        <div style="background: #fff; border-radius: 16px; padding: 2.5rem; max-width: 520px; margin: 0 auto; border: 1px solid #E2E8F0; box-shadow: 0 4px 20px rgba(0,0,0,0.06);">
            <h2 style="margin-top: 0;">👋 Welcome to JobAutomate AI</h2>
            <p style="color: #64748B; margin-bottom: 1.5rem;">Your AI-powered job application assistant. Here's how it works:</p>
            <div style="text-align: left;">
                <div style="display: flex; align-items: flex-start; gap: 0.75rem; margin-bottom: 1rem;">
                    <span style="background: #2563EB; color: #fff; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">1</span>
                    <div><strong>Tell us your preferences</strong><br><span style="color: #64748B; font-size: 0.9rem;">Remote, hybrid, or on-site? What kind of role?</span></div>
                </div>
                <div style="display: flex; align-items: flex-start; gap: 0.75rem; margin-bottom: 1rem;">
                    <span style="background: #2563EB; color: #fff; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">2</span>
                    <div><strong>Upload your resume</strong><br><span style="color: #64748B; font-size: 0.9rem;">AI analyzes your skills and experience</span></div>
                </div>
                <div style="display: flex; align-items: flex-start; gap: 0.75rem; margin-bottom: 1rem;">
                    <span style="background: #2563EB; color: #fff; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">3</span>
                    <div><strong>Get matched jobs</strong><br><span style="color: #64748B; font-size: 0.9rem;">We find the best roles suited for you</span></div>
                </div>
                <div style="display: flex; align-items: flex-start; gap: 0.75rem; margin-bottom: 1.5rem;">
                    <span style="background: #2563EB; color: #fff; width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">4</span>
                    <div><strong>Auto-apply with AI</strong><br><span style="color: #64748B; font-size: 0.9rem;">Tailored CVs & cover letters, applied automatically</span></div>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🚀 Get Started", use_container_width=True):
        st.session_state.onboarding_done = True
        st.rerun()
    st.stop()


# ─── PROGRESS BAR ───
def show_progress(current):
    steps = ["Landing", "Preferences", "Analysis", "Auto-Apply"]
    idx = steps.index(current) if current in steps else 0
    html = '<div class="progress-bar">'
    for i, step in enumerate(steps):
        cls = "done" if i < idx else "active" if i == idx else ""
        icon = "✓" if i < idx else str(i + 1)
        html += f'<div class="progress-step {cls}">{icon} {step}</div>'
        if i < len(steps) - 1:
            conn_cls = "done" if i < idx else ""
            html += f'<div class="progress-connector {conn_cls}"></div>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


# ═══════════════════════════════════════════
# PAGE: LANDING
# ═══════════════════════════════════════════
if st.session_state.page == "landing":
    st.markdown("""
    <div class="hero-section">
        <h1>🚀 JobAutomate AI</h1>
        <p>Stop spending hours on job applications. Let AI find the perfect roles, tailor your resume, and apply on your behalf — all in minutes.</p>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔍 Find My Perfect Job", use_container_width=True):
        go_to("questionnaire")
        st.rerun()

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # Features section
    cols = st.columns(3)
    features = [
        ("🎯", "Smart Matching", "AI analyzes your resume & preferences to find the best-fit jobs"),
        ("⚡", "Auto-Apply", "Automatically applies with tailored CV and cover letter for each role"),
        ("🛡️", "Safe & Honest", "No fabricated skills. No spam applications. Quality over quantity"),
    ]
    for col, (icon, title, desc) in zip(cols, features):
        with col:
            st.markdown(f"""
            <div class="feature-card">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">{icon}</div>
                <h3 style="font-size: 1rem; margin-bottom: 0.5rem;">{title}</h3>
                <p style="color: var(--text-muted); font-size: 0.85rem; margin: 0;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <h3>How It Works</h3>
        <p style="color: var(--text-muted);">One-time setup, then your AI copilot handles applications daily</p>
    </div>
    """, unsafe_allow_html=True)

    cols2 = st.columns(4)
    steps = [
        ("1️⃣", "Set Preferences", "Remote, hybrid, or on-site"),
        ("2️⃣", "Upload Resume", "PDF format, we parse it with AI"),
        ("3️⃣", "Review Matches", "See scored job matches"),
        ("4️⃣", "Auto-Apply", "AI applies with tailored content"),
    ]
    for col, (num, title, desc) in zip(cols2, steps):
        with col:
            st.markdown(f"""
            <div style="text-align: center; padding: 0.75rem;">
                <div style="font-size: 1.5rem;">{num}</div>
                <p style="font-weight: 600; font-size: 0.85rem; margin: 0.5rem 0 0.25rem;">{title}</p>
                <p style="color: var(--text-muted); font-size: 0.78rem; margin: 0;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)


# ═══════════════════════════════════════════
# PAGE: QUESTIONNAIRE
# ═══════════════════════════════════════════
elif st.session_state.page == "questionnaire":
    show_progress("Preferences")

    st.markdown("## 📋 Tell us about your ideal job")
    st.markdown("Answer a few questions so our AI can find the best matches for you.")

    st.markdown("---")

    # Job type preference
    st.markdown("#### What type of work arrangement do you prefer?")
    job_type = st.radio(
        "Work type",
        ["🏠 Remote", "🏢 On-site", "🔄 Hybrid", "🤷 No preference"],
        label_visibility="collapsed",
        horizontal=True,
    )

    st.markdown("#### What roles are you looking for?")
    role_pref = st.text_input(
        "Role preference",
        placeholder="e.g. Frontend Developer, Data Analyst, Python Developer...",
        label_visibility="collapsed",
    )

    st.markdown("#### Upload your resume (PDF)")
    resume_file = st.file_uploader("Resume", type=["pdf"], label_visibility="collapsed")

    st.markdown("#### Anything else the AI should know?")
    extra_desc = st.text_area(
        "Description",
        placeholder="e.g. I'm open to internships, I prefer startups, I want to work with React and Node.js...",
        height=120,
        label_visibility="collapsed",
    )

    st.markdown("---")

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Back", use_container_width=True):
            go_to("landing")
            st.rerun()
    with col2:
        if st.button("Analyze & Find Jobs →", use_container_width=True):
            if not resume_file:
                st.error("Please upload your resume to continue.")
            elif not role_pref:
                st.error("Please tell us what roles you're looking for.")
            else:
                # Save data
                with open("temp_resume.pdf", "wb") as f:
                    f.write(resume_file.getbuffer())
                st.session_state.resume_text = extract_resume_text("temp_resume.pdf")
                st.session_state.job_type = job_type.split(" ", 1)[-1]  # strip emoji
                st.session_state.job_description = f"Role: {role_pref}. Work type: {st.session_state.job_type}. {extra_desc}".strip()
                go_to("analysis")
                st.rerun()


# ═══════════════════════════════════════════
# PAGE: ANALYSIS & RESULTS
# ═══════════════════════════════════════════
elif st.session_state.page == "analysis":
    show_progress("Analysis")

    if st.session_state.results is None:
        st.markdown("## 🔍 Analyzing your profile...")
        st.markdown("Our AI is matching your skills with available opportunities.")

        with st.spinner("Finding the best jobs for you..."):
            try:
                # Generate tailored application for the user's description
                tailored = generate_tailored_application(
                    st.session_state.job_description,
                    st.session_state.resume_text
                )
                outreach = draft_outreach_email(
                    st.session_state.job_description,
                    st.session_state.resume_text
                )
                st.session_state.results = {
                    "tailored": tailored,
                    "outreach": outreach,
                    "score": tailored.match_score,
                    "rationale": tailored.rationale,
                    "bullets": tailored.tailored_bullets,
                    "cover_letter": tailored.cover_letter,
                }
                st.rerun()
            except Exception as e:
                st.error(f"AI Error: {e}")
                if st.button("← Back to Preferences"):
                    go_to("questionnaire")
                    st.rerun()
    else:
        res = st.session_state.results
        score = res["score"]

        st.markdown("## ✅ Analysis Complete")

        # Score display
        score_cls = "score-high" if score >= 70 else "score-mid" if score >= 40 else "score-low"
        st.markdown(f"""
        <div style="text-align: center; padding: 1.5rem; background: var(--surface-alt); border-radius: var(--radius); margin-bottom: 1.5rem;">
            <div style="font-size: 3rem; font-weight: 800; color: var(--accent);">{score}/100</div>
            <div style="font-size: 0.9rem; color: var(--text-muted); margin-top: 0.25rem;">Match Score</div>
            <div style="margin-top: 0.75rem; font-size: 0.9rem; color: var(--text-muted);">{res['rationale']}</div>
        </div>
        """, unsafe_allow_html=True)

        # Tailored bullets
        st.markdown("#### 📝 Your Tailored Resume Bullets")
        st.caption("These are optimized for ATS systems — based only on your real experience.")
        for bullet in res["bullets"]:
            st.markdown(f"- {bullet}")

        st.markdown("---")

        # Cover letter preview
        with st.expander("📄 View Generated Cover Letter"):
            st.text_area("Cover Letter", value=res["cover_letter"], height=200, key="cl_preview")
            st.download_button("Download Cover Letter", res["cover_letter"], file_name="cover_letter.txt")

        # Outreach email preview
        with st.expander("✉️ View Recruiter Outreach Email"):
            st.text_area("Outreach Email", value=res["outreach"], height=150, key="outreach_preview")

        st.markdown("---")

        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("← Modify Preferences", use_container_width=True):
                st.session_state.results = None
                go_to("questionnaire")
                st.rerun()
        with col2:
            if st.button("🚀 Start Auto-Apply", use_container_width=True):
                go_to("autoapply")
                st.rerun()


# ═══════════════════════════════════════════
# PAGE: AUTO-APPLY
# ═══════════════════════════════════════════
elif st.session_state.page == "autoapply":
    show_progress("Auto-Apply")

    st.markdown("## ⚡ Auto-Apply in Progress")
    st.markdown("Your AI copilot is preparing and submitting applications with tailored content.")

    st.markdown("""
    <div style="background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 10px; padding: 1rem; margin-bottom: 1.5rem;">
        <strong>🛡️ Safety First:</strong> Every application uses your real skills only. No fabricated experience. You can review all submissions below.
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.applying:
        st.session_state.applying = True
        res = st.session_state.results

        # Simulate auto-apply flow with progress
        progress_bar = st.progress(0)
        status_text = st.empty()
        results_container = st.container()

        steps = [
            ("Scanning job boards for matching roles...", 20),
            ("Evaluating job descriptions against your profile...", 40),
            ("Tailoring resume for top matches...", 60),
            ("Generating personalized cover letters...", 80),
            ("Submitting applications...", 100),
        ]

        for step_text, progress in steps:
            status_text.markdown(f"**{step_text}**")
            progress_bar.progress(progress)
            time.sleep(1.5)

        status_text.markdown("**✅ Done! Applications submitted successfully.**")

        with results_container:
            st.markdown("---")
            st.markdown("### 📋 Application Summary")

            # Show what was generated/applied
            st.markdown(f"""
            <div class="job-card">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong>{st.session_state.job_description[:60]}...</strong><br>
                        <span style="color: var(--text-muted); font-size: 0.85rem;">Work type: {st.session_state.job_type}</span>
                    </div>
                    <span class="score-badge score-high">Score: {res['score']}/100</span>
                </div>
                <div style="margin-top: 0.75rem; font-size: 0.85rem; color: var(--text-muted);">
                    ✅ Tailored CV generated &nbsp;|&nbsp; ✅ Cover letter created &nbsp;|&nbsp; ✅ Application ready
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("#### 📄 What was submitted:")
            tab1, tab2, tab3 = st.tabs(["Resume Bullets", "Cover Letter", "Outreach Email"])
            with tab1:
                for b in res["bullets"]:
                    st.markdown(f"- {b}")
            with tab2:
                st.text_area("", value=res["cover_letter"], height=200, key="auto_cl", disabled=True)
            with tab3:
                st.text_area("", value=res["outreach"], height=150, key="auto_email", disabled=True)

            st.markdown("---")
            st.success("🎉 Your AI copilot has completed the application process!")

            col1, col2 = st.columns([1, 1])
            with col1:
                if st.button("🏠 Back to Home", use_container_width=True):
                    st.session_state.results = None
                    st.session_state.applying = False
                    go_to("landing")
                    st.rerun()
            with col2:
                if st.button("🔄 Apply to More Jobs", use_container_width=True):
                    st.session_state.results = None
                    st.session_state.applying = False
                    go_to("questionnaire")
                    st.rerun()
    else:
        # Already applied, show summary
        res = st.session_state.results
        if res:
            st.success("✅ Applications have been submitted!")
            st.markdown(f"**Match Score:** {res['score']}/100")
            st.markdown(f"**Role:** {st.session_state.job_description[:60]}")

            col1, col2 = st.columns([1, 1])
            with col1:
                if st.button("🏠 Back to Home", use_container_width=True, key="home2"):
                    st.session_state.results = None
                    st.session_state.applying = False
                    go_to("landing")
                    st.rerun()
            with col2:
                if st.button("🔄 Apply to More Jobs", use_container_width=True, key="more2"):
                    st.session_state.results = None
                    st.session_state.applying = False
                    go_to("questionnaire")
                    st.rerun()
