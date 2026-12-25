import streamlit as st
import pandas as pd
from supabase import create_client

# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="Secure Expense Tracker",
    page_icon="💰",
    layout="wide"
)

# -----------------------------
# DATABASE CONNECTION
# IMPORTANT: Do not use cache_resource
# for this user-authenticated client.
# Each browser session gets its own client.
# -----------------------------

def connect_database():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

db = connect_database()

# -----------------------------
# SESSION INITIALIZATION
# -----------------------------

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None

# -----------------------------
# AUTHENTICATION
# -----------------------------

def save_session(session):
    st.session_state.access_token = session.access_token
    st.session_state.refresh_token = session.refresh_token

def logout():
    try:
        db.auth.sign_out()
    except Exception:
        pass

    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.rerun()

user = None

if st.session_state.access_token:

    try:
        db.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )

        user = db.auth.get_user().user

        # Keep refreshed tokens if available
        current_session = db.auth.get_session()

        if current_session:
            save_session(current_session)

    except Exception:
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        user = None

# -----------------------------
# LOGIN / REGISTER PAGE
# -----------------------------

if user is None:

    st.title("💰 Secure Expense Tracker")
    st.write("Manage your personal expenses securely.")

    choice = st.radio(
        "Choose an option",
        ["Login", "Register"],
        horizontal=True
    )

    with st.form("authentication_form"):

        email = st.text_input("Email address")

        password = st.text_input(
            "Password",
            type="password"
        )

        if choice == "Register":
            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

        submitted = st.form_submit_button(
            choice,
            use_container_width=True
        )

        if submitted:

            try:

                if not email.strip() or not password:
                    st.error("Enter your email and password.")

                elif choice == "Register":

                    if password != confirm_password:
                        st.error("Passwords do not match.")

                    elif len(password) < 8:
                        st.error("Use at least 8 characters.")

                    else:

                        response = db.auth.sign_up({
                            "email": email.strip(),
                            "password": password
                        })

                        if response.session:
                            save_session(response.session)
                            st.success("Registration successful!")
                            st.rerun()

                        else:
                            st.success(
                                "Registration successful! "
                                "Check your email for verification, "
                                "then log in."
                            )

                else:

                    response = db.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if response.session:
                        save_session(response.session)
                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Login failed. Please try again.")

            except Exception:
                st.error(
                    "Authentication failed. "
                    "Check your details and email verification."
                )

    st.stop()

# -----------------------------
# LOGGED-IN APPLICATION
# -----------------------------

st.sidebar.title("💰 Expense Tracker")

st.sidebar.write("Logged in as:")
st.sidebar.caption(user.email)

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Expense", "Manage Expenses"]
)

if st.sidebar.button("Logout", use_container_width=True):
    logout()

# -----------------------------
# FETCH CURRENT USER'S EXPENSES
# -----------------------------

def get_expenses():

    response = (
        db.table("expenses")
        .select("*")
        .order("expense_date", desc=True)
        .execute()
    )

    return pd.DataFrame(response.data)

df = get_expenses()

st.title("Personal Expense Tracker")

# -----------------------------
# DASHBOARD
# -----------------------------

if page == "Dashboard":

    st.subheader("Your Financial Dashboard")

    if not df.empty:

        total = float(df["amount"].sum())
        count = len(df)
        highest = float(df["amount"].max())

        c1, c2, c3 = st.columns(3)

        c1.metric("Total Spending", f"₹{total:.2f}")
        c2.metric("Transactions", count)
        c3.metric("Highest Expense", f"₹{highest:.2f}")

        st.subheader("Category Analysis")

        category_data = df.groupby("category")["amount"].sum()

        st.bar_chart(category_data)

        st.subheader("Monthly Spending")

        df["expense_date"] = pd.to_datetime(
            df["expense_date"]
        )

        monthly = (
            df.groupby(
                df["expense_date"].dt.to_period("M")
            )["amount"].sum()
        )

        monthly.index = monthly.index.astype(str)

        st.line_chart(monthly)

        st.subheader("Recent Transactions")

        st.dataframe(
            df.drop(columns=["user_id"], errors="ignore"),
            use_container_width=True
        )

    else:

        st.info("You have not added any expenses yet.")

# -----------------------------
# ADD EXPENSE
# -----------------------------

elif page == "Add Expense":

    st.subheader("Add a New Expense")

    with st.form("add_expense"):

        name = st.text_input("Expense Name")

        category = st.selectbox(
            "Category",
            ["Food", "Travel", "Shopping", "Education", "Other"]
        )

        amount = st.number_input(
            "Amount (₹)",
            min_value=0.0,
            step=10.0
        )

        date = st.date_input("Expense Date")

        submit = st.form_submit_button("Save Expense")

        if submit:

            if name.strip() and amount > 0:

                db.table("expenses").insert({
                    "name": name.strip(),
                    "category": category,
                    "amount": amount,
                    "expense_date": str(date),
                    "user_id": str(user.id)
                }).execute()

                st.success("Your expense has been saved!")
                st.rerun()

            else:

                st.error("Enter a valid expense name and amount.")

# -----------------------------
# MANAGE EXPENSES
# -----------------------------

elif page == "Manage Expenses":

    st.subheader("Manage Your Transactions")

    if not df.empty:

        # EDIT EXPENSE

        st.markdown("### Edit Expense")

        expense_ids = df["id"].tolist()

        selected_id = st.selectbox(
            "Choose transaction",
            expense_ids,
            format_func=lambda x: (
                f"{df.loc[df['id'] == x, 'name'].iloc[0]} "
                f"- ₹{df.loc[df['id'] == x, 'amount'].iloc[0]}"
            )
        )

        selected = df[df["id"] == selected_id].iloc[0]

        with st.form("edit_expense"):

            new_name = st.text_input(
                "Expense Name",
                value=selected["name"]
            )

            categories = [
                "Food", "Travel", "Shopping",
                "Education", "Other"
            ]

            current_category = selected["category"]

            category_index = (
                categories.index(current_category)
                if current_category in categories
                else 0
            )

            new_category = st.selectbox(
                "Category",
                categories,
                index=category_index
            )

            new_amount = st.number_input(
                "Amount",
                min_value=0.0,
                value=float(selected["amount"]),
                step=10.0
            )

            new_date = st.date_input(
                "Expense Date",
                value=pd.to_datetime(
                    selected["expense_date"]
                ).date()
            )

            update = st.form_submit_button("Update Expense")

            if update:

                if new_name.strip() and new_amount > 0:

                    db.table("expenses").update({
                        "name": new_name.strip(),
                        "category": new_category,
                        "amount": new_amount,
                        "expense_date": str(new_date)
                    }).eq("id", selected_id).execute()

                    st.success("Expense updated!")
                    st.rerun()

                else:
                    st.error("Enter valid expense details.")

        # DELETE EXPENSE

        st.markdown("### Delete Expense")

        if st.button("Delete Selected Transaction"):

            db.table("expenses").delete().eq(
                "id", selected_id
            ).execute()

            st.success("Expense deleted!")
            st.rerun()

    else:

        st.info("No expenses available to manage.")
