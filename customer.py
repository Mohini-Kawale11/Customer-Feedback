# -------------------------------------------------------------
# 💬 CUSTOMER FEEDBACK ANALYSIS SYSTEM (NLP + MYSQL + STREAMLIT)
# -------------------------------------------------------------
# Features:
# ✅ Connects to MySQL (or uses CSV fallback)
# ✅ Cleans and analyzes customer feedback
# ✅ Displays sentiment charts and insights
# ✅ Lets you add new feedback directly from the dashboard
# -------------------------------------------------------------

import pandas as pd
import mysql.connector
from textblob import TextBlob
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
import re
import datetime

# -------------------------------------------------------------
# DATABASE CONNECTION
# -------------------------------------------------------------
def get_mysql_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",          # 🧩 change this
            password="MohiniKawale@1110_",  # 🧩 change this
            database="feedback_db"    # 🧩 change this
        )
        return conn
    except Exception as e:
        st.error(f"❌ MySQL Connection Error: {e}")
        return None

# -------------------------------------------------------------
# FETCH DATA FROM DATABASE OR CSV FALLBACK
# -------------------------------------------------------------
def get_data():
    conn = get_mysql_connection()
    if conn:
        try:
            query = "SELECT * FROM customer_feedback WHERE is_deleted = 0"
            df = pd.read_sql(query, conn)

            conn.close()
            st.success("✅ Connected to MySQL and fetched data successfully!")
            return df
        except Exception as e:
            st.warning(f"MySQL query failed: {e}")

    # --- CSV fallback if MySQL fails ---
    st.info("⚠️ Using fallback sample data (CSV mode)...")
    sample_data = {
        "customer_name": ["Alice", "Bob", "Charlie", "Daisy", "Eva", "Frank"],
        "feedback": [
            "The product quality is amazing!",
            "Delivery was late and packaging was bad.",
            "Customer support was excellent.",
            "Not satisfied with the product. Poor quality.",
            "Fast delivery and good quality product.",
            "Terrible experience. Will not buy again!"
        ]
    }
    return pd.DataFrame(sample_data)


def get_deleted_feedback():
    conn = get_mysql_connection()
    if conn:
        try:
            query = "SELECT * FROM customer_feedback WHERE is_deleted = 1"
            deleted_df = pd.read_sql(query, conn)
            conn.close()
            return deleted_df
        except Exception as e:
            st.warning(f"MySQL query for deleted feedback failed: {e}")
    return pd.DataFrame(columns=["id", "customer_name", "feedback", "deleted_at"])          


# -------------------------------------------------------------
# TEXT CLEANING
# -------------------------------------------------------------
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'[^a-z\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

# -------------------------------------------------------------
# SENTIMENT ANALYSIS
# -------------------------------------------------------------
def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        return "Positive"
    elif polarity < -0.1:
        return "Negative"
    else:
        return "Neutral"

# -------------------------------------------------------------
#  INSERT FEEDBACK INTO MYSQL
# -------------------------------------------------------------
def insert_feedback(name, feedback):
    conn = get_mysql_connection()
    if conn:
        try:
            cursor = conn.cursor()   # Cursors are used to execute SQL queries in Python.
            query = "INSERT INTO customer_feedback (customer_name, feedback) VALUES (%s, %s)"
            cursor.execute(query, (name, feedback))
            conn.commit()
            conn.close()
            st.success("✅ Feedback submitted successfully and saved to MySQL!")
        except Exception as e:
            st.error(f"❌ Failed to insert feedback: {e}")
    else:
        st.warning("⚠️ MySQL not connected. Feedback not saved.")



# -------------------------------------------------------------
#  SOFT DELETE FEEDBACK
# -------------------------------------------------------------


def soft_delete_feedback(feedback_id):
    conn = get_mysql_connection()
    if conn:
        try:
            cursor = conn.cursor()
            query = """
                UPDATE customer_feedback
                SET is_deleted = 1,
                    deleted_at = %s
                WHERE id = %s
            """
            cursor.execute(query, (datetime.datetime.now(), feedback_id))
            conn.commit()
            conn.close()
            st.success("✅ Feedback marked as deleted.")
        except Exception as e:
            st.error(f"❌ Failed to delete feedback: {e}")
   


# -------------------------------------------------------------
# RESTORE FEEDBACK
# -------------------------------------------------------------
def restore_feedback(feedback_id):
    conn = get_mysql_connection()
    if conn:
        try:
            cursor = conn.cursor()
            query = """
                UPDATE customer_feedback
                SET is_deleted = 0,
                    deleted_at = NULL
                WHERE id = %s
            """
            cursor.execute(query, (feedback_id,))
            conn.commit()
            conn.close()
            st.success("✅ Feedback restored successfully.")
        except Exception as e:
            st.error(f"❌ Failed to restore feedback: {e}")
    
# --------------------------------------------------------------
# SHOW DELETED FEEDBACK   
# --------------------------------------------------------------

def show_deleted_feedback():
    st.subheader("🗑️ Deleted Feedback")

    conn = get_mysql_connection()
    if conn:  
        try:
            deleted_df = pd.read_sql("SELECT * FROM customer_feedback WHERE is_deleted = 1", conn)
            conn.close()

            if deleted_df.empty:
                st.info("No deleted feedback available.")
                return

            # --- Table header ---
            header_cols = st.columns([1, 3, 2, 1])
            header_cols[0].write("**Customer Name**")
            header_cols[1].write("**Feedback**")
            header_cols[2].write("**Deleted At**")
            header_cols[3].write("**Action**")

            # --- Each row ---
            for _, row in deleted_df.iterrows():
                cols = st.columns([1, 3, 2, 1])
                cols[0].write(row["customer_name"])
                cols[1].write(row["feedback"])
                cols[2].write(row["deleted_at"])
                restore_button = cols[3].button("♻️ Restore", key=f"restore_{row['id']}")
                if restore_button:
                    restore_feedback(row["id"])
                    st.rerun()

        except Exception as e:
            st.error(f"❌ Failed to fetch deleted feedback: {e}")



# -------------------------------------------------------------
#  VISUALIZE & ANALYZE FEEDBACK
# -------------------------------------------------------------
def visualize_feedback(df):

    # --- Clean and analyze ---
    df["cleaned_feedback"] = df["feedback"].apply(clean_text)
    df["sentiment"] = df["cleaned_feedback"].apply(analyze_sentiment)

    st.subheader("💬 Customer Feedback Table")

    # --- Create table header ---
    header_cols = st.columns([1, 3, 2, 1])
    header_cols[0].write("**Customer Name**")
    header_cols[1].write("**Feedback**")
    header_cols[2].write("**Sentiment**")
    header_cols[3].write("**Action**")

    # --- Display each row ---
    for _, row in df.iterrows():
        cols = st.columns([1, 3, 2, 1])
        cols[0].write(row["customer_name"])
        cols[1].write(row["feedback"])
        cols[2].write(row["sentiment"])
        delete_button = cols[3].button("🗑️ Delete", key=row["id"])

        if delete_button:
            soft_delete_feedback(row["id"])
            st.rerun()

    # --- Summary chart ---
    st.subheader("📊 Sentiment Summary")
    sentiment_counts = df["sentiment"].value_counts().reset_index()
    sentiment_counts.columns = ["Sentiment", "Count"]

    fig, ax = plt.subplots()
    sns.barplot(x="Sentiment", y="Count", data=sentiment_counts, ax=ax)
    plt.title("Customer Sentiment Distribution")
    st.pyplot(fig)

    # --- Sentiment Counts ---
    sentiment_counts = df["sentiment"].value_counts().reset_index()
    sentiment_counts.columns = ["Sentiment", "Count"]

    # --- Bar Chart ---
    st.subheader("📊 Sentiment Distribution")
    fig, ax = plt.subplots()
    sns.barplot(x="Sentiment", y="Count", data=sentiment_counts, ax=ax)
    plt.title("Customer Sentiment Distribution")
    st.pyplot(fig)

    # --- Pie Chart ---
    st.subheader("🥧 Sentiment Breakdown")
    fig2, ax2 = plt.subplots()
    ax2.pie(
        sentiment_counts["Count"],
        labels=sentiment_counts["Sentiment"],
        autopct="%1.1f%%",
        startangle=90
    )
    plt.title("Customer Sentiment Percentage")
    st.pyplot(fig2)

    # --- Insights ---
    total = len(df)
    pos = len(df[df["sentiment"] == "Positive"])
    neg = len(df[df["sentiment"] == "Negative"])
    neu = len(df[df["sentiment"] == "Neutral"])

    st.subheader("📈 Summary Insights")
    st.write(f"✅ **Positive Feedback:** {pos} ({(pos/total)*100:.2f}%)")
    st.write(f"❌ **Negative Feedback:** {neg} ({(neg/total)*100:.2f}%)")
    st.write(f"😐 **Neutral Feedback:** {neu} ({(neu/total)*100:.2f}%)")

# -------------------------------------------------------------
#  MAIN STREAMLIT APP
# -------------------------------------------------------------
def main():
    st.set_page_config(page_title="Customer Feedback Analysis", page_icon="💬")
    st.title("💬 Customer Feedback Analysis Dashboard")
    st.write("Analyze customer sentiment and collect feedback using NLP and MySQL.")

        # --- Sidebar Menu ---
    st.sidebar.header("📂 Navigation Menu")
    menu = ["Add Feedback", "View Analysis", "Deleted Feedback"]
    choice = st.sidebar.selectbox("Select Option", menu)


    if choice == "Add Feedback":
        # --- Add Feedback section ---
        st.subheader("📝 Submit New Customer Feedback")
        name = st.text_input("Customer Name")
        feedback = st.text_area("Enter Feedback")

        if st.button("Submit Feedback"):
            if name.strip() == "" or feedback.strip() == "":
                st.warning("⚠️ Please fill out both name and feedback.")
            else:
                insert_feedback(name, feedback)

    elif choice == "View Analysis":
        df = get_data()
        if not df.empty:
            visualize_feedback(df)
        else:
            st.warning("No feedback data available.")

    elif choice == "Deleted Feedback":
        st.subheader("🗑️ Deleted Feedback Records")
        deleted_df = get_deleted_feedback()
        if deleted_df.empty:
            st.info("No deleted feedback found.")
        else:
            for index, row in deleted_df.iterrows():
                col1, col2, col3, col4 = st.columns([2, 3, 3, 1])
                with col1:
                    st.write(row["customer_name"])
                with col2:
                    st.write(row["feedback"])
                with col3:
                    st.write(row["deleted_at"])
                with col4:
                    restore_button = st.button("♻️ Restore", key=f"restore_{row['id']}_{index}")
                if restore_button:
                    restore_feedback(row["id"])
                    st.success(f"Restored feedback ID {row['id']}")
                    st.rerun()
   
# -------------------------------------------------------------
# RUN APP
# -------------------------------------------------------------
if __name__ == "__main__":
    main()
