"""
Subscription and pricing system for JobCraft AI

Plans:
- Free: 9 applications
- Basic (₹99): 1 month unlimited
- Pro (₹299): 3 months unlimited
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

USERS_DB = Path(__file__).parent / 'users_db.json'


class Plan:
    FREE = 'free'
    BASIC = 'basic'
    PRO = 'pro'


PLAN_LIMITS = {
    Plan.FREE: {'applications': 9, 'duration_days': 0, 'price': 0},
    Plan.BASIC: {'applications': -1, 'duration_days': 30, 'price': 99},  # -1 = unlimited
    Plan.PRO: {'applications': -1, 'duration_days': 90, 'price': 299},
}


def load_users_db():
    """Load users database."""
    if not USERS_DB.exists():
        return {}
    try:
        with open(USERS_DB, 'r') as f:
            return json.load(f)
    except:
        return {}


def save_users_db(data: dict):
    """Save users database."""
    with open(USERS_DB, 'w') as f:
        json.dump(data, f, indent=2)


def get_user(user_id: str) -> dict:
    """Get user data, create if doesn't exist."""
    db = load_users_db()
    
    if user_id not in db:
        db[user_id] = {
            'plan': Plan.FREE,
            'applications_used': 0,
            'plan_start_date': None,
            'plan_end_date': None,
            'created_at': datetime.now().isoformat()
        }
        save_users_db(db)
    
    return db[user_id]


def upgrade_user(user_id: str, plan: str, payment_id: str) -> dict:
    """Upgrade user to a paid plan."""
    db = load_users_db()
    user = get_user(user_id)
    
    if plan not in [Plan.BASIC, Plan.PRO]:
        raise ValueError(f"Invalid plan: {plan}")
    
    start_date = datetime.now()
    duration_days = PLAN_LIMITS[plan]['duration_days']
    end_date = start_date + timedelta(days=duration_days)
    
    user['plan'] = plan
    user['applications_used'] = 0  # Reset counter on upgrade
    user['plan_start_date'] = start_date.isoformat()
    user['plan_end_date'] = end_date.isoformat()
    user['payment_id'] = payment_id
    
    db[user_id] = user
    save_users_db(db)
    
    return user


def can_apply(user_id: str) -> tuple[bool, str]:
    """Check if user can send an application."""
    user = get_user(user_id)
    plan = user['plan']
    apps_used = user['applications_used']
    
    # Check if paid plan expired
    if plan in [Plan.BASIC, Plan.PRO]:
        if user['plan_end_date']:
            end_date = datetime.fromisoformat(user['plan_end_date'])
            if datetime.now() > end_date:
                # Expired - downgrade to free
                user['plan'] = Plan.FREE
                user['applications_used'] = 0
                db = load_users_db()
                db[user_id] = user
                save_users_db(db)
                return False, "Plan expired. Please upgrade."
    
    # Check limits
    limit = PLAN_LIMITS[plan]['applications']
    
    if limit == -1:  # Unlimited
        return True, "OK"
    
    if apps_used >= limit:
        return False, f"Free limit reached ({limit} applications). Please upgrade."
    
    return True, "OK"


def increment_usage(user_id: str):
    """Increment application count for user."""
    db = load_users_db()
    user = get_user(user_id)
    user['applications_used'] += 1
    db[user_id] = user
    save_users_db(db)


def get_usage_stats(user_id: str) -> dict:
    """Get user's usage statistics."""
    user = get_user(user_id)
    plan = user['plan']
    limit = PLAN_LIMITS[plan]['applications']
    used = user['applications_used']
    
    remaining = "unlimited" if limit == -1 else max(0, limit - used)
    
    return {
        'plan': plan,
        'applications_used': used,
        'applications_remaining': remaining,
        'plan_end_date': user.get('plan_end_date'),
        'is_active': can_apply(user_id)[0]
    }
