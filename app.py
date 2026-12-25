import streamlit as st
import pandas as pd
from supabase import create_client

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💰",
    layout="wide"
)

# DATABASE CONNECTION
@st.cache_resource
def connect_database():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

db = connect_database()

# FETCH EXPENSES
def get_expenses():
    response = (
        db.table("expenses")
        .select("*")
        .order("expense_date", desc=True)
        .execute()
    )
    return pd.DataFrame(response.data)

# WEBSITE TITLE
st.title("💰 Personal Expense Tracker")
st.caption("Track, manage and analyze your spending.")

# NAVIGATION
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Expense", "Manage Expenses"]
)

# GET DATABASE DATA
df = get_expenses()

# -------------------------
# DASHBOARD
# -------------------------

if page == "Dashboard":

    st.header("Expense Dashboard")

    if not df.empty:

        total = float(df["amount"].sum())
        count = len(df)
        highest = float(df["amount"].max())

        c1, c2, c3 = st.columns(3)

        c1.metric("Total Spending", f"₹{total:.2f}")
        c2.metric("Transactions", count)
        c3.metric("Highest Expense", f"₹{highest:.2f}")

        st.subheader("Category-wise Spending")

        category_data = df.groupby("category")["amount"].sum()

        st.bar_chart(category_data)

        st.subheader("Monthly Spending")

        df["expense_date"] = pd.to_datetime(df["expense_date"])

        monthly = (
            df.groupby(df["expense_date"].dt.to_period("M"))["amount"]
            .sum()
        )

        monthly.index = monthly.index.astype(str)

        st.line_chart(monthly)

        st.subheader("Recent Transactions")
        st.dataframe(df, use_container_width=True)

    else:
        st.info("No expenses found. Add your first expense!")

# -------------------------
# ADD EXPENSE
# -------------------------

elif page == "Add Expense":

    st.header("Add New Expense")

    with st.form("expense_form"):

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
                    "expense_date": str(date)
                }).execute()

                st.success("Expense saved permanently!")
                st.rerun()

            else:
                st.error("Enter a valid name and amount.")

# -------------------------
# MANAGE EXPENSES
# -------------------------

elif page == "Manage Expenses":

    st.header("Manage Transactions")

    if not df.empty:

        search = st.text_input("Search expense name")

        if search:
            df = df[
                df["name"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

        st.dataframe(df, use_container_width=True)

        if not df.empty:

            expense_ids = df["id"].tolist()

            selected_id = st.selectbox(
                "Select expense to delete",
                expense_ids,
                format_func=lambda x: (
                    f"{df.loc[df['id'] == x, 'name'].iloc[0]} "
                    f"(₹{df.loc[df['id'] == x, 'amount'].iloc[0]})"
                )
            )

            if st.button("Delete Selected Expense"):
                db.table("expenses").delete().eq(
                    "id", selected_id
                ).execute()

                st.success("Expense deleted!")
                st.rerun()

    else:
        st.info("No transactions available.")
