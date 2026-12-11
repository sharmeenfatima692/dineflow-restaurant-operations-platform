
from getpass import getpass
from auth import create_staff_account

print("\n🍽️ ALADDIN RESTAURANT — CREATE STAFF ACCOUNT\n")

name = input("Staff full name: ").strip()
username = input("Username: ").strip().lower()
role = input("Role (waiter/kitchen): ").strip().lower()
pin = getpass("Enter 6–12 digit PIN: ")
confirm_pin = getpass("Confirm PIN: ")

if pin != confirm_pin:
    print("❌ PINs do not match.")
else:
    try:
        result = create_staff_account(name, username, role, pin)
        print("✅ Staff account created successfully!")
        print("Name:", name)
        print("Username:", username)
        print("Role:", role)
    except Exception as e:
        print("❌ Error:", str(e))
