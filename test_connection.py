
import os
import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

if not url or not key:
    print("ERROR: Supabase credentials missing!")
else:
    try:
        supabase = create_client(url, key)

        buckets = supabase.storage.list_buckets()

        print("SUCCESS! Supabase connected.")
        print("Project URL:", url)
        print("Storage connection verified.")

    except Exception as e:
        print("CONNECTION ERROR:", e)
