# Quick Setup Guide — JobCraft AI Auto-Apply

## ✅ **What's New — No OAuth Needed!**

Gmail OAuth setup was complex. Now you can use **SMTP with app passwords** — much simpler.

## 🚀 Quick Start (3 steps)

### 1. Start the app
```bash
D:\jobautomate\start_all.bat
```

Opens:
- Frontend: http://localhost:5173
- Backend: http://localhost:8000

### 2. Configure Email (Settings section at bottom)

#### For Gmail:
1. Go to **Settings** section at the bottom of the page
2. Click **Configure Email**
3. Fill in:
   - SMTP Host: `smtp.gmail.com`
   - SMTP Port: `587`
   - Your Email: `your-email@gmail.com`
   - App Password: [Create one here](https://myaccount.google.com/apppasswords) *(not your regular password!)*
4. Click **Save & Test**

**To create Gmail App Password:**
1. Visit https://myaccount.google.com/apppasswords
2. Select "Mail" and "Other (custom name)"
3. Enter "JobCraft AI"
4. Copy the 16-character password
5. Paste it in the settings (remove spaces)

#### For Outlook/Hotmail:
- SMTP Host: `smtp.office365.com`
- SMTP Port: `587`
- Use your regular email password

### 3. Upload Resume
In the same **Settings** section:
- Click the upload box
- Select your PDF resume
- Done!

## 📧 How to Use Auto-Apply

1. **Scroll to "One click. Multiple applications."** section
2. Edit search queries (e.g., `software engineer, python developer`)
3. Set max applications (e.g., `5`)
4. Click **Start Auto-Apply**

The AI will:
✅ Search LinkedIn, Indeed, Internshala  
✅ Find jobs matching your resume  
✅ Rank by relevance (60-100% scores)  
✅ Extract recruiter emails from job pages  
✅ Send tailored applications with your resume attached  

**You'll see a live report:**
- "Sent 4 applications out of 12 relevant jobs found"
- List of companies & match scores

## 🎯 Limits

- **Free**: 9 applications
- **Basic (₹99)**: Unlimited for 1 month
- **Pro (₹299)**: Unlimited for 3 months

Counter shows remaining applications.

## ⚠️ Important Notes

1. **Gmail App Passwords only work if:**
   - You have 2-Step Verification enabled
   - You're NOT using a Google Workspace account with advanced security

2. **Test with 1-2 applications first** to verify emails are sending correctly

3. **Recruiter emails are auto-extracted** — not all job postings have them visible. The system sends emails only to jobs where it finds a recruiter email.

4. **Your resume stays local** — uploaded to `D:\jobautomate\internshala-bot\uploaded_resume.pdf`

5. **Email config stays local** — saved in `D:\jobautomate\internshala-bot\email_config.json`

## 🐛 Troubleshooting

**"Email not configured"**
→ Complete Settings section first (scroll to bottom)

**"Resume not uploaded"**
→ Upload your resume in Settings section

**"Application limit reached"**
→ Upgrade to Basic/Pro plan

**"SMTP authentication failed"**
→ Gmail: Make sure you're using an **App Password**, not your regular password  
→ Outlook: Check your password is correct

**"No jobs found"**
→ Try broader search terms (e.g., just "software engineer" instead of "senior full-stack blockchain engineer")

## 📊 What Gets Logged

Check these files to see what happened:
- `internshala-bot/applied.json` — jobs you applied to
- `internshala-bot/failed.json` — errors
- `internshala-bot/skipped.json` — low-match jobs

## 🔒 Security

- Your email password is stored **encrypted locally** in `email_config.json`
- Nothing is sent to external servers
- You can delete `email_config.json` anytime to remove credentials
- Resume is stored locally, never uploaded to cloud

## ❓ Still stuck?

The backend API runs on `:8000`. Check logs in the minimized PowerShell window for errors.
