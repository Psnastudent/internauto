"""
Simple SMTP email sender (no OAuth needed)
Works with Gmail app passwords, Outlook, etc.
"""

import smtplib
import json
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

CONFIG_PATH = Path(__file__).parent / 'email_config.json'


def load_config() -> dict:
    """Load email config from JSON."""
    if not CONFIG_PATH.exists():
        return {}
    try:
        with open(CONFIG_PATH, 'r') as f:
            return json.load(f)
    except:
        return {}


def save_config(smtp_host: str, smtp_port: int, email: str, password: str):
    """Save SMTP config."""
    config = {
        'smtp_host': smtp_host,
        'smtp_port': smtp_port,
        'email': email,
        'password': password
    }
    with open(CONFIG_PATH, 'w') as f:
        json.dump(config, f, indent=2)


def is_configured() -> bool:
    """Check if email is configured."""
    config = load_config()
    return bool(config.get('email') and config.get('password'))


def send_email_smtp(to_email: str, subject: str, body: str, resume_path: str = None) -> dict:
    """Send email via SMTP with optional resume attachment."""
    config = load_config()
    
    if not is_configured():
        return {'status': 'error', 'message': 'Email not configured'}
    
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = config['email']
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Body
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach resume if provided
        if resume_path and Path(resume_path).exists():
            with open(resume_path, 'rb') as f:
                resume_data = f.read()
            
            attachment = MIMEApplication(resume_data, _subtype='pdf')
            attachment.add_header('Content-Disposition', 'attachment', filename='Resume.pdf')
            msg.attach(attachment)
        
        # Send via SMTP
        with smtplib.SMTP(config['smtp_host'], config['smtp_port']) as server:
            server.starttls()
            server.login(config['email'], config['password'])
            server.send_message(msg)
        
        return {'status': 'sent', 'to': to_email}
    
    except Exception as e:
        return {'status': 'error', 'message': str(e)}


def test_connection(smtp_host: str, smtp_port: int, email: str, password: str) -> dict:
    """Test SMTP connection."""
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(email, password)
        return {'status': 'success', 'message': 'Connection successful'}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
