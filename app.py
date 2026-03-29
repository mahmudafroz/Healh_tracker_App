import sqlite3
from datetime import date, timedelta

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Health Tracker Dashboard", layout="wide")

DB_PATH = "health_tracker.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS health_tracker (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tracked_date TEXT NOT NULL UNIQUE,
            entry_created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            wakeup_time TEXT,
            bedtime TEXT,
            weight_kg REAL,
            water_liters REAL,
            steps INTEGER,
            exercise_notes TEXT,
            diet_followed_percent INTEGER
        )
        """
    )
    conn.commit()
    return conn


conn = get_connection()
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS weekly_measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracked_monday TEXT NOT NULL UNIQUE,
        week_label TEXT,
        estimated_weight_kg REAL,
        current_weight_kg REAL,
        hip_in REAL,
        waist_in REAL,
        chest_in REAL,
        entry_created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """
)
conn.commit()


def load_data() -> pd.DataFrame:
    df = pd.read_sql_query(
        "SELECT * FROM health_tracker ORDER BY tracked_date ASC",
        conn,
    )
    if df.empty:
        return df

    df["tracked_date"] = pd.to_datetime(df["tracked_date"])
    return df


def load_weekly_measurements() -> pd.DataFrame:
    df = pd.read_sql_query(
        "SELECT * FROM weekly_measurements ORDER BY tracked_monday ASC",
        conn,
    )
    if df.empty:
        return df

    df["tracked_monday"] = pd.to_datetime(df["tracked_monday"])
    return df


NAV_OPTIONS = [
    "Home",
    "Add Daily Entry",
    "Add Weekly Measurements",
    "Data Table",
]


def render_daily_dashboard() -> None:
    st.header("Daily dashboard")
    df = load_data()

    if df.empty:
        st.info("No daily entries yet. Add your first record using **Add Daily Entry** above or in the sidebar.")
    else:
        latest = df.iloc[-1]
        first = df.iloc[0]

        avg_weight = df["weight_kg"].dropna().mean()
        avg_water = df["water_liters"].dropna().mean()
        avg_steps = df["steps"].dropna().mean()
        avg_diet = df["diet_followed_percent"].dropna().mean()
        weight_change = None
        if pd.notna(first["weight_kg"]) and pd.notna(latest["weight_kg"]):
            weight_change = latest["weight_kg"] - first["weight_kg"]

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Latest Weight", f"{latest['weight_kg']:.2f} lbs" if pd.notna(latest["weight_kg"]) else "—")
        c2.metric("Average Weight", f"{avg_weight:.2f} lbs" if pd.notna(avg_weight) else "—")
        c3.metric("Average Water", f"{avg_water:.1f} L" if pd.notna(avg_water) else "—")
        c4.metric("Average Steps", f"{avg_steps:,.0f}" if pd.notna(avg_steps) else "—")
        c5.metric(
            "Weight Change",
            f"{weight_change:+.2f} lbs" if weight_change is not None else "—",
        )

        c6, c7 = st.columns(2)
        c6.metric("Average Diet Followed", f"{avg_diet:.0f}%" if pd.notna(avg_diet) else "—")
        c7.metric("Total Days Tracked", len(df))

        st.subheader("Weight Trend")
        weight_df = df[["tracked_date", "weight_kg"]].dropna().set_index("tracked_date")
        st.line_chart(weight_df)

        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Steps by Day")
            steps_df = df[["tracked_date", "steps"]].dropna().set_index("tracked_date")
            st.bar_chart(steps_df)

            st.subheader("Water Intake")
            water_df = df[["tracked_date", "water_liters"]].dropna().set_index("tracked_date")
            st.line_chart(water_df)

        with col_right:
            st.subheader("Diet Followed %")
            diet_df = df[["tracked_date", "diet_followed_percent"]].dropna().set_index("tracked_date")
            st.bar_chart(diet_df)

            st.subheader("Recent Entries")
            recent_df = df.sort_values("tracked_date", ascending=False).head(7).copy()
            recent_df["tracked_date"] = recent_df["tracked_date"].dt.strftime("%Y-%m-%d")
            st.dataframe(
                recent_df[
                    [
                        "tracked_date",
                        "weight_kg",
                        "water_liters",
                        "steps",
                        "diet_followed_percent",
                        "exercise_notes",
                    ]
                ].rename(
                    columns={
                        "tracked_date": "Tracked Date",
                        "weight_kg": "Weight (lbs)",
                        "water_liters": "Water (liters)",
                        "steps": "Steps",
                        "diet_followed_percent": "Diet Followed (%)",
                        "exercise_notes": "Exercise Notes",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )


def render_weekly_dashboard() -> None:
    st.header("Weekly body measurements")
    wdf = load_weekly_measurements()

    if wdf.empty:
        st.info("No weekly measurements yet. Add your first Monday entry using **Add Weekly Measurements** above or in the sidebar.")
    else:
        latest = wdf.iloc[-1]
        first = wdf.iloc[0]

        total_weight_change = None
        hip_change = None
        waist_change = None
        chest_change = None

        if pd.notna(first["current_weight_kg"]) and pd.notna(latest["current_weight_kg"]):
            total_weight_change = latest["current_weight_kg"] - first["current_weight_kg"]
        if pd.notna(first["hip_in"]) and pd.notna(latest["hip_in"]):
            hip_change = latest["hip_in"] - first["hip_in"]
        if pd.notna(first["waist_in"]) and pd.notna(latest["waist_in"]):
            waist_change = latest["waist_in"] - first["waist_in"]
        if pd.notna(first["chest_in"]) and pd.notna(latest["chest_in"]):
            chest_change = latest["chest_in"] - first["chest_in"]

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Latest Weight", f"{latest['current_weight_kg']:.2f} lbs" if pd.notna(latest["current_weight_kg"]) else "—")
        c2.metric("Weight Change", f"{total_weight_change:+.2f} lbs" if total_weight_change is not None else "—")
        c3.metric("Hip Change", f"{hip_change:+.2f} in" if hip_change is not None else "—")
        c4.metric("Waist Change", f"{waist_change:+.2f} in" if waist_change is not None else "—")
        c5.metric("Chest Change", f"{chest_change:+.2f} in" if chest_change is not None else "—")

        st.subheader("Current Weight Trend")
        weight_compare = wdf[["tracked_monday", "current_weight_kg"]].copy()
        st.line_chart(weight_compare.set_index("tracked_monday"))

        left, right = st.columns(2)
        with left:
            st.subheader("Hip and Waist Trend")
            body_df = wdf[["tracked_monday", "hip_in", "waist_in"]].copy()
            st.line_chart(body_df.set_index("tracked_monday"))
        with right:
            st.subheader("Chest Trend")
            chest_df = wdf[["tracked_monday", "chest_in"]].copy()
            st.line_chart(chest_df.set_index("tracked_monday"))

        st.subheader("Weekly Measurement Table")
        show_wdf = wdf.copy()
        show_wdf["tracked_monday"] = show_wdf["tracked_monday"].dt.strftime("%Y-%m-%d")
        st.dataframe(
            show_wdf[
                [
                    "tracked_monday",
                    "week_label",
                    "current_weight_kg",
                    "hip_in",
                    "waist_in",
                    "chest_in",
                ]
            ].rename(
                columns={
                    "tracked_monday": "Measurement Monday",
                    "week_label": "Week Label",
                    "current_weight_kg": "Current Weight (lbs)",
                    "hip_in": "Hip (in)",
                    "waist_in": "Waist (in)",
                    "chest_in": "Chest (in)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ---------- Sidebar ----------
st.sidebar.title("Health Tracker")
page = st.sidebar.radio("Go to", NAV_OPTIONS, key="main_nav")

# ---------- Home Page ----------
if page == "Home":
    st.title("Health Tracker")
    st.caption("Overview of daily habits and weekly body measurements.")

    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Add Daily Entry", use_container_width=True, key="home_add_daily"):
            st.session_state.main_nav = "Add Daily Entry"
            st.rerun()
    with b2:
        if st.button("Add Weekly Measurements", use_container_width=True, key="home_add_weekly"):
            st.session_state.main_nav = "Add Weekly Measurements"
            st.rerun()
    with b3:
        if st.button("Data Table", use_container_width=True, key="home_data_table"):
            st.session_state.main_nav = "Data Table"
            st.rerun()

    st.divider()
    render_daily_dashboard()
    st.divider()
    render_weekly_dashboard()

# ---------- Add Entry Page ----------
elif page == "Add Daily Entry":
    st.title("Add Yesterday's Health Data")
    st.write("Enter the data for the previous day. The tracked date defaults to yesterday.")

    yesterday = date.today() - timedelta(days=1)

    with st.form("daily_entry_form"):
        tracked_date = st.date_input("Tracked Date", value=yesterday)
        col1, col2 = st.columns(2)

        with col1:
            wakeup_time = st.time_input("Wake-up Time", value=None)
            weight_kg = st.number_input("Weight (lbs)", min_value=0.0, step=0.01, format="%.2f")
            water_liters = st.number_input("Water (liters)", min_value=0.0, step=0.1, format="%.1f")

        with col2:
            bedtime = st.time_input("Bedtime", value=None)
            steps = st.number_input("Steps", min_value=0, step=100)
            diet_followed_percent = st.slider("Diet Followed (%)", min_value=0, max_value=100, value=80)

        exercise_notes = st.text_area("Exercise Notes", placeholder="Example: Squat and pull, leg day, 20 min cardio")

        submitted = st.form_submit_button("Save Entry")

        if submitted:
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO health_tracker (
                        tracked_date, wakeup_time, bedtime, weight_kg, water_liters,
                        steps, exercise_notes, diet_followed_percent
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tracked_date.isoformat(),
                        wakeup_time.strftime("%H:%M") if wakeup_time else None,
                        bedtime.strftime("%H:%M") if bedtime else None,
                        float(weight_kg) if weight_kg else None,
                        float(water_liters) if water_liters else None,
                        int(steps) if steps else 0,
                        exercise_notes.strip(),
                        int(diet_followed_percent),
                    ),
                )
                conn.commit()
                st.success(f"Entry saved for {tracked_date}.")
            except Exception as e:
                st.error(f"Could not save the entry: {e}")

# ---------- Weekly Measurements Page ----------
elif page == "Add Weekly Measurements":
    st.title("Add Weekly Body Measurements")
    st.write("Use this page for your Monday body measurements.")

    today = date.today()
    current_monday = today - timedelta(days=today.weekday())

    with st.form("weekly_measurement_form"):
        tracked_monday = st.date_input("Measurement Monday", value=current_monday)
        week_label = st.text_input("Week Label", value="")

        c1, c2, c3 = st.columns(3)
        with c1:
            current_weight_kg = st.number_input("Current Weight (lbs)", min_value=0.0, step=0.01, format="%.2f")
        with c2:
            hip_in = st.number_input("Hip (in)", min_value=0.0, step=0.01, format="%.2f")
            waist_in = st.number_input("Waist (in)", min_value=0.0, step=0.01, format="%.2f")
        with c3:
            chest_in = st.number_input("Chest (in)", min_value=0.0, step=0.01, format="%.2f")

        submitted = st.form_submit_button("Save Weekly Measurements")

        if submitted:
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO weekly_measurements (
                        tracked_monday, week_label, current_weight_kg,
                        hip_in, waist_in, chest_in
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tracked_monday.isoformat(),
                        week_label.strip(),
                        float(current_weight_kg) if current_weight_kg else None,
                        float(hip_in) if hip_in else None,
                        float(waist_in) if waist_in else None,
                        float(chest_in) if chest_in else None,
                    ),
                )
                conn.commit()
                st.success(f"Weekly measurements saved for {tracked_monday}.")
            except Exception as e:
                st.error(f"Could not save weekly measurements: {e}")

# ---------- Data Table Page ----------
elif page == "Data Table":
    st.title("All Tracked Data")
    df = load_data()
    wdf = load_weekly_measurements()

    st.subheader("Daily Entries")
    if df.empty:
        st.info("No daily data found yet.")
    else:
        display_df = df.copy()
        display_df["tracked_date"] = display_df["tracked_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(
            display_df.rename(
                columns={
                    "tracked_date": "Tracked Date",
                    "entry_created_at": "Entry Created At",
                    "wakeup_time": "Wake-up Time",
                    "bedtime": "Bedtime",
                    "weight_kg": "Weight (lbs)",
                    "water_liters": "Water (liters)",
                    "steps": "Steps",
                    "exercise_notes": "Exercise Notes",
                    "diet_followed_percent": "Diet Followed (%)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        csv = display_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Daily CSV",
            data=csv,
            file_name="health_tracker_data.csv",
            mime="text/csv",
        )

    st.subheader("Weekly Measurements")
    if wdf.empty:
        st.info("No weekly measurements found yet.")
    else:
        display_wdf = wdf.drop(columns=["estimated_weight_kg"], errors="ignore").copy()
        display_wdf["tracked_monday"] = display_wdf["tracked_monday"].dt.strftime("%Y-%m-%d")
        st.dataframe(
            display_wdf.rename(
                columns={
                    "tracked_monday": "Measurement Monday",
                    "week_label": "Week Label",
                    "current_weight_kg": "Current Weight (lbs)",
                    "hip_in": "Hip (in)",
                    "waist_in": "Waist (in)",
                    "chest_in": "Chest (in)",
                    "entry_created_at": "Entry Created At",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        weekly_csv = display_wdf.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Weekly CSV",
            data=weekly_csv,
            file_name="weekly_measurements_data.csv",
            mime="text/csv",
        )
