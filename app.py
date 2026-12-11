import os
import hmac
import uuid
from datetime import datetime, date, time
from html import escape

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

try:
    import bcrypt
except ImportError:
    bcrypt = None

try:
    import requests
except ImportError:
    requests = None


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()
def get_setting(name, default=""):
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = default

    return os.getenv(name) or value
st.set_page_config(
    page_title="Aladdin Restaurant",
    page_icon="🍽️",
    layout="wide"
)


# ==================================================
# APP THEME
# ==================================================

st.markdown("""
<style>

/* =================================
   ALADDIN RESTAURANT - LIGHT THEME
================================= */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background-color: #F8F9FD !important;
    color: #273247 !important;
}

.stApp p,
.stApp label,
.stApp span,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp div {
    color: #273247;
}

h1, h2, h3 {
    color: #273247 !important;
}

[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"],
[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E7E8F0 !important;
    border-radius: 12px !important;
}

[data-testid="stExpander"] summary {
    background-color: #FFFFFF !important;
    color: #273247 !important;
}

[data-testid="stExpander"] summary * {
    color: #273247 !important;
}

[data-testid="stAlert"],
[data-testid="stNotification"],
.stAlert {
    background-color: #EAF7EF !important;
    border: 1px solid #C9EAD5 !important;
    color: #315F43 !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"] *,
[data-testid="stNotification"] *,
.stAlert * {
    color: #315F43 !important;
}

.stButton button,
.stDownloadButton button {
    background-color: #E9E7F7 !important;
    color: #514A87 !important;
    border: 1px solid #D8D3F0 !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
}

.stButton button *,
.stDownloadButton button * {
    color: #514A87 !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #DCD8F1 !important;
}

.stButton button:disabled,
.stDownloadButton button:disabled {
    background-color: #F0F1F5 !important;
    color: #9298A5 !important;
    border: 1px solid #E1E3E9 !important;
    opacity: 1 !important;
}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    background-color: #FFFFFF !important;
    color: #273247 !important;
    border: 1px solid #D9DCE7 !important;
    border-radius: 8px !important;
}

.stTextInput button,
.stNumberInput button {
    background-color: #F3F4FA !important;
    color: #514A87 !important;
}

[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    color: #273247 !important;
    border-color: #D9DCE7 !important;
}

[data-baseweb="popover"],
[data-baseweb="menu"],
[role="listbox"] {
    background-color: #FFFFFF !important;
    color: #273247 !important;
}

[role="option"] {
    background-color: #FFFFFF !important;
    color: #273247 !important;
}

[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label {
    color: #273247 !important;
}

[data-testid="stSidebar"] {
    background-color: #F0EFF9 !important;
}

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    background-color: #FFFFFF !important;
    color: #273247 !important;
}

hr {
    border-color: #E5E7EF !important;
}

a {
    color: #7166B5 !important;
}

@media (max-width: 768px) {
    .block-container {
        padding: 1rem !important;
    }
}

</style>
""", unsafe_allow_html=True)
SUPABASE_URL = get_setting("SUPABASE_URL")

SUPABASE_KEY = (
    get_setting("SUPABASE_SECRET_KEY")
    or get_setting("SUPABASE_SERVICE_ROLE_KEY")
    or get_setting("SUPABASE_KEY")
)

OWNER_PIN = get_setting("OWNER_PIN") or get_setting("OWNER_MASTER_PIN")

OWNER_PIN = get_setting("OWNER_PIN") or get_setting("OWNER_MASTER_PIN")
STAFF_COMMON_PIN = os.getenv("STAFF_COMMON_PIN", "").strip()

WA_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
WA_PHONE_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WA_VERSION = os.getenv("WHATSAPP_API_VERSION", "v22.0")


@st.cache_resource
def get_db():

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("Supabase credentials missing in .env")

    return create_client(SUPABASE_URL, SUPABASE_KEY)


try:
    db = get_db()

except Exception as exc:

    st.error("Supabase connection configuration error.")
    st.code(str(exc))
    st.stop()


# ==================================================
# DATABASE HELPERS
# ==================================================

def rows(table, columns="*"):

    return (
        db.table(table)
        .select(columns)
        .execute()
        .data or []
    )


def control_row():

    result = (
        db.table("restaurant_control")
        .select("*")
        .eq("id", 1)
        .limit(1)
        .execute()
        .data or []
    )

    if not result:
        raise RuntimeError("Restaurant control row missing.")

    return result[0]


def set_restaurant_lock(unlocked):

    db.table("restaurant_control").update({
        "is_unlocked": unlocked,
        "session_id": str(uuid.uuid4()) if unlocked else None,
        "updated_at": datetime.now().astimezone().isoformat()
    }).eq("id", 1).execute()


def logout():

    for key in (
        "access_granted",
        "role",
        "staff_id",
        "staff_name",
        "cart"
    ):
        st.session_state.pop(key, None)

    st.session_state.access_granted = False
    st.session_state.cart = []

    st.rerun()


def money(value):

    return f"₹{float(value or 0):,.2f}"


def get_table_name(table_id):

    if table_id is None:
        return "Parcel"

    found = (
        db.table("restaurant_tables")
        .select("table_number")
        .eq("id", table_id)
        .limit(1)
        .execute()
        .data or []
    )

    if found:
        return f"Table {found[0]['table_number']}"

    return "Table"


def order_items(order_id):

    return (
        db.table("order_items")
        .select("*")
        .eq("order_id", order_id)
        .execute()
        .data or []
    )


def payment_rows():

    return (
        db.table("payments")
        .select("*")
        .eq("payment_status", "paid")
        .execute()
        .data or []
    )


def change_status(order_id, status):

    db.table("orders").update({
        "status": status
    }).eq("id", order_id).execute()


def current_menu():

    categories = (
        db.table("menu_categories")
        .select("*")
        .eq("active", True)
        .order("name")
        .execute()
        .data or []
    )

    items = (
        db.table("menu_items")
        .select("*")
        .eq("active", True)
        .execute()
        .data or []
    )

    variants = (
        db.table("menu_variants")
        .select("*")
        .eq("active", True)
        .execute()
        .data or []
    )

    return categories, items, variants


# ==================================================
# DISCOUNT HELPERS
# ==================================================

def active_discount_options():

    discounts = (
        db.table("discounts")
        .select("*")
        .eq("active", True)
        .execute()
        .data or []
    )

    now = datetime.now().time()
    valid = []

    for discount in discounts:

        start = discount.get("start_time")
        end = discount.get("end_time")

        if start and end:

            try:

                start_time = time.fromisoformat(start)
                end_time = time.fromisoformat(end)

                if start_time <= end_time:
                    in_window = start_time <= now <= end_time
                else:
                    in_window = now >= start_time or now <= end_time

                if not in_window:
                    continue

            except Exception:
                continue

        valid.append(discount)

    return valid


def discount_amount(discount, subtotal):

    if not discount:
        return 0.0

    dtype = (
        discount.get("discount_type") or ""
    ).lower()

    value = float(discount.get("discount_value") or 0)

    if dtype in ("percentage", "percent", "%"):

        return min(subtotal, subtotal * value / 100)

    if dtype in ("fixed", "flat", "amount"):

        return min(subtotal, value)

    return 0.0


# ==================================================
# RECEIPT GENERATION
# ==================================================

def receipt_html(order, items, payment=None):

    lines = ""

    for item in items:

        quantity = int(item.get("quantity") or 0)
        price = float(item.get("unit_price") or 0)

        lines += f"""
        <tr>
            <td>
                {escape(str(item.get('item_name', '')))}
                <br>
                <small>{escape(str(item.get('portion_name') or ''))}</small>
            </td>
            <td>{quantity}</td>
            <td>₹{price:.2f}</td>
            <td>₹{quantity * price:.2f}</td>
        </tr>
        """

    return f"""
    <!doctype html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Restaurant Receipt</title>

        <style>
            * {{ box-sizing: border-box; }}
            html, body {{
                background: #ffffff !important;
                color: #172033 !important;
                margin: 0;
                padding: 0;
                font-family: Arial, Helvetica, sans-serif;
            }}
            body {{
                width: 100%;
                max-width: 760px;
                margin: 0 auto;
                padding: 28px;
                font-size: 14px;
                line-height: 1.5;
            }}
            h2 {{
                text-align: center;
                color: #172033 !important;
                margin: 0 0 4px;
                font-size: 25px;
            }}
            p {{
                color: #26344d !important;
                margin: 7px 0;
                text-align: center;
            }}
            hr {{ border: 0; border-top: 1px dashed #9aa7ba; margin: 18px 0; }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 18px;
            }}
            th, td {{
                border-bottom: 1px solid #dce3ef;
                padding: 10px 7px;
                text-align: left;
                color: #172033 !important;
            }}
            th {{
                background: #eef2f8;
                font-weight: bold;
            }}
            .total {{
                font-size: 21px;
                font-weight: bold;
                text-align: right;
                color: #14213d !important;
                margin-top: 18px;
            }}
            .receipt-meta {{
                text-align: left;
            }}
            button {{
                display: block;
                margin: 22px auto 0;
                padding: 10px 22px;
                background: #2457c5;
                color: white;
                border: 0;
                border-radius: 6px;
                cursor: pointer;
            }}
            @media print {{
                body {{ max-width: 100%; padding: 10px; }}
                button {{ display: none; }}
            }}
            @media (max-width: 520px) {{
                body {{ padding: 12px; font-size: 12px; }}
                th, td {{ padding: 7px 3px; }}
            }}
        </style>
    </head>

    <body>

        <h2>ALADDIN RESTAURANT</h2>
        <p>Restaurant Receipt</p>

        <hr>

        <p class="receipt-meta">
            Order: {escape(str(order.get('order_number', '')))}
        </p>

        <p class="receipt-meta">
            {escape(get_table_name(order.get('table_id')))}
            |
            {escape(str(order.get('order_type', '')).upper())}
        </p>

        <p class="receipt-meta">
            Customer:
            {escape(str(order.get('customer_name') or 'Walk-in'))}
        </p>

        <p class="receipt-meta">
            Phone:
            {escape(str(order.get('customer_phone') or '-'))}
        </p>

        <table>
            <thead>
                <tr>
                    <th>Item</th>
                    <th>Qty</th>
                    <th>Rate</th>
                    <th>Amount</th>
                </tr>
            </thead>
            <tbody>
                {lines}
            </tbody>
        </table>

        <p class="total">
            Total: ₹{float(order.get('total_amount') or 0):.2f}
        </p>

        <p>
            Discount:
            ₹{float(order.get('discount_amount') or 0):.2f}
        </p>

        <p>
            Payment:
            {escape(str((payment or {}).get('payment_method') or 'Pending'))}
        </p>

        <hr>

        <p>Thank you! Visit again.</p>

        <button onclick="window.print()">
            Print Receipt
        </button>

    </body>
    </html>
    """
# ==================================================
# WHATSAPP CLOUD API
# ==================================================

def send_whatsapp_template(
    phone,
    template_name,
    language="en",
    components=None
):

    if not (WA_TOKEN and WA_PHONE_ID and requests):
        raise RuntimeError(
            "WhatsApp Cloud API is not configured. "
            "Add WHATSAPP_ACCESS_TOKEN and "
            "WHATSAPP_PHONE_NUMBER_ID to .env."
        )

    number = "".join(
        character for character in str(phone)
        if character.isdigit()
    )

    if len(number) == 10:
        number = "91" + number

    payload = {
        "messaging_product": "whatsapp",
        "to": number,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language}
        }
    }

    if components:
        payload["template"]["components"] = components

    url = (
        f"https://graph.facebook.com/"
        f"{WA_VERSION}/{WA_PHONE_ID}/messages"
    )

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {WA_TOKEN}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=20
    )

    response.raise_for_status()
    return response.json()


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "access_granted": False,
    "role": None,
    "staff_id": None,
    "staff_name": None,
    "cart": []
}

for key, default in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ==================================================
# MAIN HEADER
# ==================================================

st.title("🍽️ ALADDIN RESTAURANT")
st.caption("Restaurant Management System")
st.divider()


# ==================================================
# RESTAURANT CONTROL & LOGIN
# ==================================================

try:
    control = control_row()

except Exception as exc:
    st.error("Restaurant control check failed.")
    st.code(str(exc))
    st.stop()


if not control.get("is_unlocked"):

    st.warning("🔒 Restaurant is locked")

    with st.form("owner_unlock"):

        pin = st.text_input(
            "Owner Master PIN",
            type="password"
        )

        submitted = st.form_submit_button(
            "Unlock Restaurant",
            use_container_width=True
        )

    if submitted:

        if OWNER_PIN and hmac.compare_digest(pin, OWNER_PIN):

            set_restaurant_lock(True)

            st.session_state.access_granted = True
            st.session_state.role = "Owner"
            st.session_state.staff_name = "Owner"

            st.rerun()

        else:
            st.error("Incorrect owner PIN.")

    st.stop()


st.success("🟢 Restaurant is UNLOCKED")


# ==================================================
# LOGIN SCREEN
# ==================================================

if not st.session_state.access_granted:

    st.subheader("Sign in to Dashboard")

    login_role = st.radio(
        "Choose access",
        ["Owner", "Waiter", "Kitchen"],
        horizontal=True
    )

    if login_role == "Owner":

        with st.form("owner_login"):

            pin = st.text_input(
                "Owner Master PIN",
                type="password"
            )

            ok = st.form_submit_button(
                "Open Owner Dashboard",
                use_container_width=True
            )

        if ok:

            if OWNER_PIN and hmac.compare_digest(pin, OWNER_PIN):

                st.session_state.update({
                    "access_granted": True,
                    "role": "Owner",
                    "staff_id": None,
                    "staff_name": "Owner"
                })

                st.rerun()

            else:
                st.error("Incorrect Owner PIN.")

    else:

        with st.form("staff_login"):

            pin = st.text_input(
                "Common Staff PIN",
                type="password"
            )

            ok = st.form_submit_button(
                "Sign In",
                use_container_width=True
            )

        if ok:

            if (
                STAFF_COMMON_PIN
                and hmac.compare_digest(
                    pin,
                    STAFF_COMMON_PIN
                )
            ):

                st.session_state.update({
                    "access_granted": True,
                    "role": login_role,
                    "staff_id": None,
                    "staff_name": login_role
                })

                st.rerun()

            else:
                st.error("Incorrect Staff PIN.")

    st.stop()


# ==================================================
# LOCK STATUS CHECK
# ==================================================

try:

    latest = control_row()

    if not latest.get("is_unlocked"):

        st.session_state.access_granted = False
        st.session_state.role = None
        st.session_state.cart = []

        st.warning("Restaurant has been locked by owner.")
        st.stop()

except Exception as exc:

    st.error("Could not verify restaurant lock status.")
    st.code(str(exc))
    st.stop()


role = (st.session_state.role or "").title()

st.caption(
    f"Signed in: {st.session_state.get('staff_name') or role} · {role}"
)


# ==================================================
# OWNER DASHBOARD
# ==================================================

if role == "Owner":

    st.header("👑 Owner Dashboard")

    all_orders = rows("orders")
    paid_payments = payment_rows()

    paid_order_ids = {
        payment.get("order_id")
        for payment in paid_payments
    }

    today = date.today()

    today_orders = [
        order for order in all_orders
        if str(order.get("created_at", ""))[:10]
        == today.isoformat()
    ]

    today_ids = {
        order["id"] for order in today_orders
    }

    today_sales = sum(
        float(payment.get("amount") or 0)
        for payment in paid_payments
        if payment.get("order_id") in today_ids
    )

    active_tables = (
        db.table("restaurant_tables")
        .select("id")
        .eq("active", True)
        .execute()
        .data or []
    )

    pending_count = sum(
        1 for order in all_orders
        if order.get("status") in (
            "new", "preparing", "ready"
        )
    )

    c = st.columns(4)

    c[0].metric("Active Tables", len(active_tables))
    c[1].metric("Today's Orders", len(today_orders))
    c[2].metric("Today's Paid Sales", money(today_sales))
    c[3].metric("Pending Orders", pending_count)

    # TODAY'S ORDERS

    with st.expander("📋 Today's Orders", expanded=True):

        if today_orders:

            for order in sorted(
                today_orders,
                key=lambda x: x.get("created_at", ""),
                reverse=True
            ):

                st.write(
                    f"**{order.get('order_number')}** · "
                    f"{get_table_name(order.get('table_id'))} · "
                    f"{order.get('status', '').upper()} · "
                    f"{money(order.get('total_amount'))}"
                )

        else:
            st.info("No orders today.")

    # BILLING

    st.divider()
    st.header("🧾 Billing & Receipts")

    billable = [
        order for order in all_orders
        if order.get("status") in (
            "ready", "served", "completed"
        )
    ]

    unpaid = [
        order for order in billable
        if order["id"] not in paid_order_ids
    ]

    if unpaid:

        order_map = {
            order["id"]: order for order in unpaid
        }

        selected_id = st.selectbox(
            "Select unpaid order",
            list(order_map),
            format_func=lambda x: (
                f"{order_map[x].get('order_number')} · "
                f"{get_table_name(order_map[x].get('table_id'))} · "
                f"{money(order_map[x].get('total_amount'))}"
            )
        )

        order = order_map[selected_id]
        items = order_items(selected_id)

        st.write(
            f"Customer: {order.get('customer_name') or 'Walk-in'} · "
            f"{order.get('customer_phone') or '-'}"
        )

        for item in items:

            amount = (
                float(item.get("quantity") or 0)
                * float(item.get("unit_price") or 0)
            )

            st.write(
                f"{item.get('item_name')} "
                f"({item.get('portion_name') or ''}) "
                f"× {item.get('quantity')} — {money(amount)}"
            )

        st.subheader(
            f"Bill Total: {money(order.get('total_amount'))}"
        )

        with st.form("collect_payment"):

            method = st.selectbox(
                "Payment Method",
                ["cash", "upi", "card", "other"]
            )

            confirm = st.form_submit_button(
                "Confirm Payment",
                type="primary"
            )

        if confirm:

            already = (
                db.table("payments")
                .select("id")
                .eq("order_id", selected_id)
                .eq("payment_status", "paid")
                .limit(1)
                .execute()
                .data or []
            )

            if already:

                st.warning("Payment already recorded.")

            else:

                db.table("payments").insert({
                    "order_id": selected_id,
                    "amount": float(
                        order.get("total_amount") or 0
                    ),
                    "payment_method": method,
                    "payment_status": "paid"
                }).execute()

                db.table("orders").update({
                    "status": "completed"
                }).eq("id", selected_id).execute()

                st.success("Payment recorded successfully.")
                st.rerun()

    else:
        st.success("No unpaid ready/served orders.")

    # RECEIPTS

    recent_paid = [
        order for order in all_orders
        if order["id"] in paid_order_ids
    ]

    if recent_paid:

        receipt_order = st.selectbox(
            "Print / Download Receipt",
            [order["id"] for order in recent_paid],
            format_func=lambda x: next(
                order for order in recent_paid
                if order["id"] == x
            ).get("order_number")
        )

        receipt = next(
            order for order in recent_paid
            if order["id"] == receipt_order
        )

        payment = next(
            (
                p for p in paid_payments
                if p.get("order_id") == receipt_order
            ),
            None
        )

        html = receipt_html(
            receipt,
            order_items(receipt_order),
            payment
        )

        st.components.v1.html(
            html,
            height=650,
            scrolling=True
        )

        st.download_button(
            "Download Receipt HTML",
            html,
            file_name=(
                f"receipt_{receipt.get('order_number')}.html"
            ),
            mime="text/html"
        )

    # BUSINESS ANALYTICS

    st.divider()
    st.header("📊 Business Analytics")

    paid_orders = [
        order for order in all_orders
        if order["id"] in paid_order_ids
    ]

    def parse_day(order):

        try:

            return datetime.fromisoformat(
                str(order.get("created_at")).replace(
                    "Z", "+00:00"
                )
            ).date()

        except Exception:
            return None

    week_orders = [
        order for order in paid_orders
        if parse_day(order)
        and 0 <= (today - parse_day(order)).days < 7
    ]

    month_orders = [
        order for order in paid_orders
        if parse_day(order)
        and parse_day(order).year == today.year
        and parse_day(order).month == today.month
    ]

    def paid_sum(orders):

        ids = {
            order["id"] for order in orders
        }

        return sum(
            float(payment.get("amount") or 0)
            for payment in paid_payments
            if payment.get("order_id") in ids
        )

    analytics = st.columns(3)

    analytics[0].metric(
        "Today's Revenue",
        money(today_sales)
    )

    analytics[1].metric(
        "Last 7 Days",
        money(paid_sum(week_orders))
    )

    analytics[2].metric(
        "This Month",
        money(paid_sum(month_orders))
    )

    method_totals = {}

    for payment in paid_payments:

        method = payment.get("payment_method") or "other"

        method_totals[method] = (
            method_totals.get(method, 0)
            + float(payment.get("amount") or 0)
        )

    if method_totals:
        st.bar_chart(method_totals)

    else:
        st.info("No paid transactions yet.")
            # ==================================================
    # CUSTOMER MANAGEMENT
    # ==================================================

    st.divider()
    st.header("👥 Customer Management")

    customers = rows("customers")

    orders_with_customer = rows(
        "orders",
        "id,customer_id,status"
    )

    order_to_customer = {
        order["id"]: order.get("customer_id")
        for order in orders_with_customer
    }

    spending = {}
    counts = {}

    for order in orders_with_customer:

        customer_id = order.get("customer_id")

        if customer_id and order.get("status") != "cancelled":

            counts[customer_id] = (
                counts.get(customer_id, 0) + 1
            )

    for payment in paid_payments:

        customer_id = order_to_customer.get(
            payment.get("order_id")
        )

        if customer_id:

            spending[customer_id] = (
                spending.get(customer_id, 0)
                + float(payment.get("amount") or 0)
            )

    search = st.text_input(
        "Search customer by name or phone",
        key="cust_search"
    )

    metrics = st.columns(3)

    metrics[0].metric("Total Customers", len(customers))

    metrics[1].metric(
        "Repeat Customers",
        sum(1 for count in counts.values() if count > 1)
    )

    metrics[2].metric(
        "Lifetime Paid Revenue",
        money(sum(spending.values()))
    )

    for customer in customers:

        if search.lower() not in (
            str(customer.get("name", ""))
            + " "
            + str(customer.get("phone", ""))
        ).lower():

            continue

        with st.expander(
            f"{customer.get('name')} · {customer.get('phone')}"
        ):

            customer_id = customer["id"]

            st.write(
                f"Orders: {counts.get(customer_id, 0)} · "
                f"Lifetime Spending: "
                f"{money(spending.get(customer_id, 0))}"
            )

            consent = st.checkbox(
                "Customer has opted in to WhatsApp offers",
                value=bool(customer.get("whatsapp_consent")),
                key=f"consent_{customer_id}"
            )

            if st.button(
                "Save Consent",
                key=f"saveconsent_{customer_id}"
            ):

                db.table("customers").update({
                    "whatsapp_consent": consent
                }).eq("id", customer_id).execute()

                st.success("Consent updated.")
                st.rerun()


    # ==================================================
    # DISCOUNTS & LUNCH OFFERS
    # ==================================================

    st.divider()
    st.header("🏷️ Discounts & Lunch Offers")

    with st.expander("Create Discount"):

        with st.form("new_discount"):

            discount_name = st.text_input("Offer Name")

            discount_type = st.selectbox(
                "Discount Type",
                ["percentage", "fixed"]
            )

            discount_value = st.number_input(
                "Discount Value",
                min_value=0.01,
                step=1.0
            )

            start_time = st.time_input(
                "Start Time",
                value=time(12, 0)
            )

            end_time = st.time_input(
                "End Time",
                value=time(15, 0)
            )

            create_offer = st.form_submit_button(
                "Create Offer"
            )

        if create_offer:

            if not discount_name.strip():

                st.error("Offer name is required.")

            else:

                db.table("discounts").insert({
                    "name": discount_name.strip(),
                    "discount_type": discount_type,
                    "discount_value": discount_value,
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "active": True
                }).execute()

                st.success("Offer created.")
                st.rerun()

    discounts = rows("discounts")

    for discount in discounts:

        st.write(
            f"**{discount.get('name')}** · "
            f"{discount.get('discount_type')} "
            f"{discount.get('discount_value')} · "
            f"{'Active' if discount.get('active') else 'Inactive'}"
        )

        if discount.get("active"):

            if st.button(
                "Deactivate",
                key=f"deact_{discount['id']}"
            ):

                db.table("discounts").update({
                    "active": False
                }).eq("id", discount["id"]).execute()

                st.rerun()


    # ==================================================
    # WHATSAPP OFFERS
    # ==================================================

    st.divider()
    st.header("📲 WhatsApp Offers")

    st.caption(
        "Official WhatsApp Cloud API integration. "
        "Normal WhatsApp Business app alone does not enable automated API sending."
    )

    eligible = [
        customer for customer in customers
        if customer.get("whatsapp_consent")
    ]

    with st.form("wa_campaign"):

        template = st.text_input(
            "Approved WhatsApp Template Name",
            placeholder="lunch_offer"
        )

        language = st.text_input(
            "Template Language Code",
            value="en"
        )

        send = st.form_submit_button(
            f"Send to opted-in customers ({len(eligible)})"
        )

    if send:

        if not eligible:

            st.warning("No customers have opted in.")

        elif not template.strip():

            st.error("Enter the approved template name.")

        else:

            success = 0
            failures = []

            for customer in eligible:

                try:

                    send_whatsapp_template(
                        customer.get("phone"),
                        template.strip(),
                        language.strip()
                    )

                    success += 1

                except Exception as exc:

                    failures.append(
                        f"{customer.get('phone')}: {exc}"
                    )

            st.success(
                f"Sent to {success} customer(s)."
            )

            if failures:

                st.error("Some messages failed.")
                st.write("\n".join(failures[:10]))


    # ==================================================
    # RESTAURANT CONTROL
    # ==================================================

    st.divider()
    st.header("🔒 Restaurant Control")

    if st.button(
        "LOCK ALL DEVICES",
        type="primary",
        use_container_width=True
    ):

        set_restaurant_lock(False)
        logout()


# ==================================================
# WAITER DASHBOARD
# ==================================================

elif role == "Waiter":

    st.header("📱 Waiter Dashboard")

    st.caption(
        "Create orders, manage tables and track kitchen updates."
    )

    # READY ORDER NOTIFICATIONS

    ready_orders = (
        db.table("orders")
        .select("id,order_number,order_type,table_id")
        .eq("status", "ready")
        .order("created_at", desc=True)
        .limit(20)
        .execute()
        .data or []
    )

    if ready_orders:

        st.success(
            f"🔔 {len(ready_orders)} order(s) ready for service!"
        )

        for order in ready_orders:

            st.write(
                f"**{order.get('order_number')}** · "
                f"{get_table_name(order.get('table_id'))} · READY"
            )

    st.divider()
    st.subheader("➕ Create New Order")

    tables = (
        db.table("restaurant_tables")
        .select("*")
        .eq("active", True)
        .order("table_number")
        .execute()
        .data or []
    )

    categories, items, variants = current_menu()

    if not items or not variants:

        st.warning(
            "Owner must add active menu items and prices first."
        )

    else:

        order_type = st.radio(
            "Order Type",
            ["Dine In", "Parcel"],
            horizontal=True
        )

        table_id = None

        if order_type == "Dine In":

            if not tables:

                st.error("No active tables available.")
                st.stop()

            table_map = {
                f"Table {table['table_number']}": table["id"]
                for table in tables
            }

            selected_table = st.selectbox(
                "Select Table",
                list(table_map)
            )

            table_id = table_map[selected_table]

        customer_name = st.text_input(
            "Customer Name",
            key="waiter_customer_name"
        )

        customer_phone = st.text_input(
            "Customer Phone Number",
            key="waiter_customer_phone"
        )

        item_map = {
            item["id"]: item
            for item in items
        }

        selected_item = st.selectbox(
            "Food Item",
            list(item_map),
            format_func=lambda x: item_map[x]["name"]
        )

        available_variants = [
            variant for variant in variants
            if variant["item_id"] == selected_item
        ]

        if available_variants:

            variant_map = {
                variant["id"]: variant
                for variant in available_variants
            }

            selected_variant = st.selectbox(
                "Portion",
                list(variant_map),
                format_func=lambda x: (
                    f"{variant_map[x]['portion_name']} · "
                    f"{money(variant_map[x]['price'])}"
                )
            )

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                value=1,
                step=1
            )

            instructions = st.text_input(
                "Special Instructions",
                key="waiter_instructions"
            )

            if st.button(
                "➕ Add Item to Cart",
                use_container_width=True
            ):

                variant = variant_map[selected_variant]

                st.session_state.cart.append({
                    "variant_id": variant["id"],
                    "item_name": item_map[selected_item]["name"],
                    "portion_name": variant["portion_name"],
                    "quantity": int(quantity),
                    "unit_price": float(variant["price"]),
                    "special_instructions": instructions.strip()
                })

                st.success("Item added to cart.")
                st.rerun()

        st.divider()
        st.subheader("🛒 Current Cart")

        subtotal = 0.0

        for index, item in enumerate(
            st.session_state.cart
        ):

            line_total = (
                int(item["quantity"])
                * float(item["unit_price"])
            )

            subtotal += line_total

            col1, col2 = st.columns([5, 1])

            col1.write(
                f"**{item['item_name']}** "
                f"({item['portion_name']}) "
                f"× {item['quantity']} = {money(line_total)}"
            )

            if col2.button(
                "Remove",
                key=f"remove_cart_{index}"
            ):

                st.session_state.cart.pop(index)
                st.rerun()

        st.write(f"Subtotal: **{money(subtotal)}**")

        available_discounts = active_discount_options()

        discount_map = {
            "No Discount": None
        }

        discount_map.update({
            (
                f"{d['name']} "
                f"({d.get('discount_type')} "
                f"{d.get('discount_value')})"
            ): d
            for d in available_discounts
        })

        selected_discount = st.selectbox(
            "Available Offer",
            list(discount_map)
        )

        discount = discount_amount(
            discount_map[selected_discount],
            subtotal
        )

        total = max(0, subtotal - discount)

        st.write(f"Discount: **{money(discount)}**")
        st.subheader(f"Total: {money(total)}")
                # ==================================================
        # SEND ORDER TO KITCHEN
        # ==================================================

        if st.button(
            "📨 SEND ORDER TO KITCHEN",
            type="primary",
            use_container_width=True,
            disabled=not st.session_state.cart
        ):

            if (
                not customer_name.strip()
                or not customer_phone.strip()
            ):

                st.error(
                    "Enter customer name and phone number."
                )

            else:

                try:

                    existing_customer = (
                        db.table("customers")
                        .select("id")
                        .eq("phone", customer_phone.strip())
                        .limit(1)
                        .execute()
                        .data or []
                    )

                    if existing_customer:

                        customer_id = existing_customer[0]["id"]

                        db.table("customers").update({
                            "name": customer_name.strip()
                        }).eq("id", customer_id).execute()

                    else:

                        customer = (
                            db.table("customers")
                            .insert({
                                "name": customer_name.strip(),
                                "phone": customer_phone.strip(),
                                "whatsapp_consent": False
                            })
                            .execute()
                            .data[0]
                        )

                        customer_id = customer["id"]

                    order_number = (
                        datetime.now().strftime(
                            "AL%Y%m%d%H%M%S"
                        )
                        + str(uuid.uuid4())[:4].upper()
                    )

                    order = (
                        db.table("orders")
                        .insert({

                            "order_number": order_number,

                            "order_type": (
                                "dine_in"
                                if order_type == "Dine In"
                                else "parcel"
                            ),

                            "table_id": table_id,
                            "customer_id": customer_id,
                            "customer_name": customer_name.strip(),
                            "customer_phone": customer_phone.strip(),
                            "status": "new",
                            "subtotal": subtotal,
                            "discount_amount": discount,
                            "tax_amount": 0,
                            "total_amount": total

                        })
                        .execute()
                        .data[0]
                    )

                    order_payload = []

                    for item in st.session_state.cart:

                        order_payload.append({

                            "order_id": order["id"],
                            "variant_id": item["variant_id"],
                            "item_name": item["item_name"],
                            "portion_name": item["portion_name"],
                            "quantity": item["quantity"],
                            "unit_price": item["unit_price"],
                            "special_instructions": (
                                item["special_instructions"]
                            )

                        })

                    try:

                        db.table("order_items").insert(
                            order_payload
                        ).execute()

                    except Exception:

                        db.table("orders").delete().eq(
                            "id",
                            order["id"]
                        ).execute()

                        raise

                    st.session_state.cart = []

                    st.success(
                        f"Order {order_number} sent to kitchen!"
                    )

                    st.rerun()

                except Exception as exc:

                    st.error("Order could not be saved.")
                    st.code(str(exc))


# ==================================================
# KITCHEN LIVE DASHBOARD
# ==================================================

elif role == "Kitchen":

    st.header("👨‍🍳 Kitchen Live Display")

    st.caption(
        "Incoming orders refresh automatically."
    )

    @st.fragment(run_every="5s")
    def kitchen_orders():

        active_orders = (
            db.table("orders")
            .select("*")
            .in_("status", ["new", "preparing"])
            .order("created_at")
            .execute()
            .data or []
        )

        if not active_orders:

            st.success("No pending kitchen orders.")
            return

        for order in active_orders:

            with st.container(border=True):

                st.subheader(
                    f"Order {order.get('order_number')} · "
                    f"{get_table_name(order.get('table_id'))}"
                )

                st.write(
                    f"Customer: "
                    f"{order.get('customer_name') or 'Walk-in'}"
                )

                st.info(
                    f"Status: {order.get('status', '').upper()}"
                )

                items = order_items(order["id"])

                for item in items:

                    st.write(
                        f"**{item.get('item_name')}** "
                        f"({item.get('portion_name') or ''}) "
                        f"× {item.get('quantity')}"
                    )

                    if item.get("special_instructions"):

                        st.warning(
                            f"Instructions: "
                            f"{item['special_instructions']}"
                        )

                if order.get("status") == "new":

                    if st.button(
                        "▶ START PREPARING",
                        key=f"start_{order['id']}",
                        type="primary",
                        use_container_width=True
                    ):

                        change_status(
                            order["id"],
                            "preparing"
                        )

                        st.rerun()

                elif order.get("status") == "preparing":

                    if st.button(
                        "✅ MARK AS READY",
                        key=f"ready_{order['id']}",
                        type="primary",
                        use_container_width=True
                    ):

                        change_status(
                            order["id"],
                            "ready"
                        )

                        st.rerun()

    kitchen_orders()

    st.divider()
    st.subheader("📦 Recently Ready Orders")

    ready_orders = (
        db.table("orders")
        .select(
            "order_number,table_id,order_type,created_at"
        )
        .eq("status", "ready")
        .order("created_at", desc=True)
        .limit(10)
        .execute()
        .data or []
    )

    if ready_orders:

        for order in ready_orders:

            st.success(
                f"{order.get('order_number')} · "
                f"{get_table_name(order.get('table_id'))} · READY"
            )

    else:

        st.info("No recently ready orders.")


# ==================================================
# UNKNOWN ROLE
# ==================================================

else:

    st.error(
        f"Unknown role '{role}'. "
        "Ask owner to check the staff role."
    )


# ==================================================
# DEVICE LOGOUT
# ==================================================

if st.session_state.get("access_granted"):

    st.divider()

    if st.button(
        "🚪 LOGOUT FROM THIS DEVICE",
        use_container_width=True
    ):

        logout()