# JobCraft AI — Setup Guide

A two-page web app for internship hunting:

1. **Multi-platform search** (`/`) — find internships across LinkedIn,
   Indeed, Naukri and Internshala, ranked against your resume. Get
   AI-suggested answers for application questions and email recruiters
   directly.
2. **Internshala auto-apply** (`/internshala`) — log in with your
   Internshala credentials (and an optional browser session log), and the
   bot finds matching internships, AI-answers every application question,
   and submits them automatically.

Plus an **Email** page (`/email`) to wire up auto-mail.

---

## 1. Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- A free **Gemini API key** → https://aistudio.google.com/app/apikey

---

## 2. Backend setup

```bat
cd internshala-bot
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

> The Gemini API key is **not** stored in a file — you paste it into the
> web UI on each page, and it's passed per-request to the backend.
> (A `.env` with `GEMINI_API_KEY` still works as a fallback for the CLI bot.)

---

## 3. Frontend setup

```bat
cd web
npm install
```

---

## 4. Run everything

From the project root, double-click **`start_all.bat`** (or run it from a
terminal). It launches:

- FastAPI backend → http://localhost:8000  (health: `/health`)
- React frontend → http://localhost:5173

To run them manually instead:

```bat
REM Terminal 1 — backend
cd internshala-bot
venv\Scripts\activate
uvicorn api:app --host 127.0.0.1 --port 8000 --reload

REM Terminal 2 — frontend
cd web
npm run dev
```

---

## 5. Using the app

### Page 1 — Multi-platform search
1. Upload your resume (PDF).
2. Paste your Gemini API key.
3. Choose how many internships you want and which platforms.
4. Hit **Find internships**. Results are ranked by match score.
5. For any result:
   - **Suggest answer** → paste an application question, get an AI answer.
   - **Mail recruiter** → send an email (resume auto-attached) if an email
     was found on the listing. Requires the Email page to be configured.

### Page 2 — Internshala auto-apply
1. Upload your resume.
2. Enter your Internshala **email + password**.
3. (Optional but recommended) Upload a **browser session log** to skip
   login/captcha — see the in-app guide at `/guide/session`.
4. Paste your Gemini API key, set a target count.
5. Toggle **Dry run** to fill forms without submitting (safe test).
6. Hit **Start auto-apply** — progress streams live, including every
   AI-answered question.

### Email page
1. Pick a preset (Gmail/Outlook/…), enter your address + **app password**.
   - Gmail requires an [app password](https://support.google.com/accounts/answer/185833),
     not your normal password.
2. **Save & test** verifies the SMTP connection.
3. Send a test mail to confirm delivery.

---

## 6. Security notes

- Credentials and API keys are sent only to the **local** backend
  (`127.0.0.1`) — nothing leaves your machine except the actual job-site
  logins and Gemini calls you initiate.
- The browser session log is equivalent to being logged in — don't share
  or commit it. Files like `session.json`, `email_config.json`,
  `uploaded_resume.pdf` and `uploaded_session.json` stay local.
- Scrapers are best-effort; job sites change their markup and may
  rate-limit. LinkedIn/Naukri/Indeed use public guest search and may
  return fewer results when throttled.
