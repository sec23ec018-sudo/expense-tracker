
import streamlit as st
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💰",
    layout="wide"
)

# Initialize expense storage
if "expenses" not in st.session_state:
    st.session_state.expenses = []

# Website heading
st.title("💰 Personal Expense Tracker")
st.write("Manage and analyze your daily expenses.")

# Sidebar
st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a page",
    ["Dashboard", "Add Expense", "View Expenses"]
)

# Convert expenses into a DataFrame
df = pd.DataFrame(st.session_state.expenses)

# DASHBOARD
if page == "Dashboard":

    st.subheader("Expense Dashboard")

    if not df.empty:

        total = df["Amount"].sum()
        count = len(df)
        highest = df["Amount"].max()

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Spending", f"₹{total:.2f}")
        col2.metric("Transactions", count)
        col3.metric("Highest Expense", f"₹{highest:.2f}")

        st.subheader("Category-wise Spending")

        category_data = df.groupby("Category")["Amount"].sum()

        st.bar_chart(category_data)

        st.subheader("Recent Transactions")

        st.dataframe(df, use_container_width=True)

    else:
        st.info("No expenses yet. Add your first expense!")

# ADD EXPENSE
elif page == "Add Expense":

    st.subheader("Add a New Expense")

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

        submitted = st.form_submit_button("Add Expense")

        if submitted:

            if name.strip() and amount > 0:

                st.session_state.expenses.append({
                    "Name": name,
                    "Category": category,
                    "Amount": amount,
                    "Date": str(date)
                })

                st.success("Expense added successfully!")

            else:
                st.error("Enter a valid name and amount.")

# VIEW EXPENSES
elif page == "View Expenses":

    st.subheader("All Transactions")

    if not df.empty:

        selected_category = st.selectbox(
            "Filter by Category",
            ["All"] + sorted(df["Category"].unique().tolist())
        )

        if selected_category != "All":
            filtered_df = df[
                df["Category"] == selected_category
            ]
        else:
            filtered_df = df

        st.dataframe(filtered_df, use_container_width=True)

        csv = filtered_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Expense Report",
            data=csv,
            file_name="expense_report.csv",
            mime="text/csv"
        )

    else:
        st.info("No transactions available.")
