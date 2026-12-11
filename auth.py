
import os
import bcrypt
import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

# Server-side Supabase connection
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_KEY")

@st.cache_resource
def get_supabase():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise ValueError("Supabase server credentials are missing.")
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def hash_pin(pin):
    """Securely hash a staff PIN."""
    pin_bytes = pin.encode("utf-8")
    return bcrypt.hashpw(pin_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_staff_login(username, pin):
    """Verify username and PIN against the staff database."""
    try:
        db = get_supabase()

        result = (
            db.table("staff_accounts")
            .select("id, full_name, username, role, pin_hash, active")
            .eq("username", username.strip())
            .eq("active", True)
            .limit(1)
            .execute()
        )

        if not result.data:
            return None

        staff = result.data[0]
        stored_hash = staff["pin_hash"].encode("utf-8")

        if bcrypt.checkpw(pin.encode("utf-8"), stored_hash):
            return {
                "id": staff["id"],
                "name": staff["full_name"],
                "username": staff["username"],
                "role": staff["role"]
            }

        return None

    except Exception:
        return None


def create_staff_account(full_name, username, role, pin):
    """Create a staff account with a hashed PIN."""
    if role not in ("waiter", "kitchen"):
        raise ValueError("Invalid staff role.")

    if not pin.isdigit() or not 6 <= len(pin) <= 12:
        raise ValueError("PIN must contain 6–12 digits.")

    db = get_supabase()

    data = {
        "full_name": full_name.strip(),
        "username": username.strip().lower(),
        "role": role,
        "pin_hash": hash_pin(pin),
        "active": True
    }

    return (
        db.table("staff_accounts")
        .insert(data)
        .execute()
    )
