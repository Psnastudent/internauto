# What Changed — Simplified Flow

## Before (Complex OAuth Setup)
```
❌ Create Google Cloud project
❌ Enable Gmail API
❌ Create OAuth credentials
❌ Download JSON file
❌ Complex authorization flow
❌ Token refresh handling
```

## Now (Simple SMTP)
```
✅ Get Gmail App Password (1 click)
✅ Paste it in Settings
✅ Done!
```

---

## Complete Flow (3 minutes total)

### Step 1: Settings (30 seconds)
1. Open http://localhost:5173
2. Scroll to bottom **Settings** section
3. Upload your resume PDF
4. Click "Configure Email"
5. Enter:
   - `smtp.gmail.com` / `587`
   - Your email
   - App password from https://myaccount.google.com/apppasswords
6. Click "Save & Test"

### Step 2: Auto-Apply (1 minute)
1. Scroll to **"One click. Multiple applications."**
2. Verify search terms look good
3. Set max apps (start with 3 for testing)
4. Click **"Start Auto-Apply"**

### Step 3: Watch It Work (1-2 minutes)
AI will:
- Search LinkedIn, Indeed, Internshala
- Find 20-40 jobs matching your keywords
- Analyze your resume against each job
- Rank by match score (60-100%)
- Extract recruiter emails
- Send tailored applications

You'll see:
```
✅ Auto-apply completed!
   Sent 3 applications out of 8 relevant jobs found

Applications Sent:
✓ Software Engineer - Microsoft (92% match)
✓ Python Developer - Stripe (87% match)  
✓ Full Stack Engineer - Razorpay (84% match)
```

---

## What Makes It Work

**Resume Analysis**
- Extracts your skills, experience, projects
- Stored once, used for all applications

**Job Search**
- Searches 3 platforms simultaneously
- Finds 20-40 jobs per query

**AI Ranking**
- Scores each job 0-100 based on your resume
- Considers: skills, seniority, domain, keywords
- Only sends to 70%+ matches

**Email Personalization**
- Each email mentions specific role + company
- References relevant experience from YOUR resume
- Attaches your PDF resume
- No fabrication — grounded in real skills

---

## Files Created/Modified

**Backend (Python)**
- `smtp_email.py` — Simple SMTP sender
- `api.py` — Streamlined API (13 routes)
- `email_config.json` — Your SMTP credentials (created on first config)
- `uploaded_resume.pdf` — Your resume (uploaded once)

**Frontend (React)**
- `SettingsSimple.jsx` — Resume + email config UI
- `AutoApply.jsx` — One-click automation UI
- `App.jsx` — Wired everything together

**Docs**
- `QUICK_START.md` — This guide

---

## Security Notes

✅ **Email password stored locally** (`email_config.json`)  
✅ **Resume stays on your machine** (`uploaded_resume.pdf`)  
✅ **No OAuth tokens to manage**  
✅ **No cloud uploads**  
✅ **Delete config file anytime to remove credentials**  

---

## Next: Test It!

1. Run `D:\jobautomate\start_all.bat`
2. Open http://localhost:5173
3. Complete Settings (bottom of page)
4. Click "Start Auto-Apply"
5. Check results in 1-2 minutes

**Start with 2-3 applications for testing**, then scale up once you verify emails are sending correctly.
