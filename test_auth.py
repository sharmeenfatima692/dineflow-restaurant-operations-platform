
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

if not url or not key:
    print("ERROR: Supabase credentials missing.")
else:
    try:
        supabase = create_client(url, key)
        result = (
            supabase.table("staff_accounts")
            .select("id")
            .limit(1)
            .execute()
        )
        print("SUCCESS: Supabase connection working!")
        print("Staff accounts table accessible.")
    except Exception as e:
        print("CONNECTION ERROR:", str(e))
