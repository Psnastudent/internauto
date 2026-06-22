"""
Gmail OAuth + Email sending for JobCraft AI

Handles:
- OAuth flow for Gmail access
- Send emails via Gmail API
- Store/refresh tokens securely
"""

import os
import base64
import json
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.send']
TOKEN_PATH = Path(__file__).parent / 'gmail_token.json'
CREDENTIALS_PATH = Path(__file__).parent / 'gmail_credentials.json'


def get_auth_url() -> str:
    """Get OAuth URL for user to authorize Gmail access."""
    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(
            "gmail_credentials.json not found. "
            "Create OAuth credentials at https://console.cloud.google.com/"
        )
    
    flow = Flow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        scopes=SCOPES,
        redirect_uri='http://localhost:8001/api/gmail/callback'
    )
    
    auth_url, _ = flow.authorization_url(prompt='consent')
    return auth_url


def handle_oauth_callback(code: str) -> dict:
    """Exchange OAuth code for tokens and save."""
    flow = Flow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        scopes=SCOPES,
        redirect_uri='http://localhost:8001/api/gmail/callback'
    )
    
    flow.fetch_token(code=code)
    creds = flow.credentials
    
    # Save token
    token_data = {
        'token': creds.token,
        'refresh_token': creds.refresh_token,
        'token_uri': creds.token_uri,
        'client_id': creds.client_id,
        'client_secret': creds.client_secret,
        'scopes': creds.scopes
    }
    
    with open(TOKEN_PATH, 'w') as f:
        json.dump(token_data, f)
    
    return {'status': 'connected', 'email': 'user@gmail.com'}


def get_gmail_service():
    """Get authenticated Gmail API service."""
    if not TOKEN_PATH.exists():
        return None
    
    with open(TOKEN_PATH, 'r') as f:
        token_data = json.load(f)
    
    creds = Credentials(
        token=token_data['token'],
        refresh_token=token_data.get('refresh_token'),
        token_uri=token_data['token_uri'],
        client_id=token_data['client_id'],
        client_secret=token_data['client_secret'],
        scopes=token_data['scopes']
    )
    
    # Refresh if expired
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        # Save refreshed token
        token_data['token'] = creds.token
        with open(TOKEN_PATH, 'w') as f:
            json.dump(token_data, f)
    
    return build('gmail', 'v1', credentials=creds)


def send_email(to_email: str, subject: str, body: str, resume_path: str = None) -> dict:
    """Send email via Gmail API with optional resume attachment."""
    service = get_gmail_service()
    if not service:
        raise ValueError("Gmail not connected. Authorize first.")
    
    message = MIMEMultipart()
    message['To'] = to_email
    message['Subject'] = subject
    
    message.attach(MIMEText(body, 'plain'))
    
    # Attach resume if provided
    if resume_path and Path(resume_path).exists():
        from email.mime.application import MIMEApplication
        with open(resume_path, 'rb') as f:
            resume_data = f.read()
        
        resume_attachment = MIMEApplication(resume_data, _subtype='pdf')
        resume_attachment.add_header(
            'Content-Disposition',
            'attachment',
            filename='Resume.pdf'
        )
        message.attach(resume_attachment)
    
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    
    try:
        sent = service.users().messages().send(
            userId='me',
            body={'raw': raw}
        ).execute()
        return {'status': 'sent', 'message_id': sent['id']}
    except Exception as e:
        return {'status': 'failed', 'error': str(e)}


def is_gmail_connected() -> bool:
    """Check if Gmail is connected."""
    return TOKEN_PATH.exists()


def disconnect_gmail():
    """Remove Gmail token."""
    if TOKEN_PATH.exists():
        TOKEN_PATH.unlink()
