"""
app.py
AI Career Path Recommender — Streamlit app.

Run with:  streamlit run app.py
"""

import os
from collections import defaultdict

import streamlit as st
from dotenv import load_dotenv

import database as db
from recommender import rank_careers, generate_personalized_roadmap, load_careers

load_dotenv()
db.init_db()

st.set_page_config(page_title="AI Career Path Recommender", page_icon="🎯", layout="wide")

ALL_SKILLS = sorted({s for c in load_careers() for s in c["skills"]})

# ---------- Sidebar: user selection ----------
st.sidebar.title("🎯 Career Recommender")
st.sidebar.caption("Personalized career paths for interns & students")

existing_users = db.list_users()
mode = st.sidebar.radio("User", ["New profile", "Returning user"], index=0 if not existing_users else 1)

if mode == "Returning user" and existing_users:
    username = st.sidebar.selectbox("Select your name", existing_users)
else:
    username = st.sidebar.text_input("Enter your name", value="")

if not os.environ.get("OPENAI_API_KEY"):
    st.sidebar.info("No OPENAI_API_KEY set — using rule-based roadmap templates. "
                     "Add a key in `.env` for AI-generated personalized roadmaps.")

if not username:
    st.title("AI Career Path Recommender")
    st.write("Enter your name in the sidebar to get started.")
    st.stop()

user_id = db.get_or_create_user(username)

tab_profile, tab_progress, tab_history = st.tabs(
    ["🧭 Get Recommendations", "📈 Progress Tracker", "🕓 History"]
)

# ---------- Tab 1: Get Recommendations ----------
with tab_profile:
    st.header("Build your profile")
    col1, col2 = st.columns(2)

    with col1:
        selected_skills = st.multiselect(
            "Your skills",
            options=ALL_SKILLS,
            help="Pick every skill you currently have, even at a beginner level.",
        )
        custom_skills = st.text_input("Other skills not listed above (comma-separated)")

    with col2:
        interests = st.text_area(
            "Describe your interests",
            placeholder="e.g. I enjoy working with data, curious about AI ethics, "
                        "like building small tools and automating things...",
            height=140,
        )

    if st.button("Get My Recommendations", type="primary"):
        all_skills = selected_skills + [s.strip().lower() for s in custom_skills.split(",") if s.strip()]

        if not all_skills and not interests.strip():
            st.warning("Add at least a few skills or a sentence about your interests first.")
        else:
            db.save_profile(user_id, all_skills, interests)
            matches = rank_careers(all_skills, interests, top_n=3)
            db.save_recommendations(user_id, matches)
            st.session_state["matches"] = matches
            st.session_state["all_skills"] = all_skills
            st.session_state["interests"] = interests

    if "matches" in st.session_state:
        st.divider()
        st.subheader("Your top career matches")

        for i, match in enumerate(st.session_state["matches"]):
            with st.container(border=True):
                colA, colB = st.columns([3, 1])
                with colA:
                    st.markdown(f"### {i+1}. {match['title']}")
                    st.write(match["description"])
                with colB:
                    st.metric("Match score", f"{match['score']*100:.0f}%")

                st.markdown(f"**Tools used:** {', '.join(match['tools'])}")
                if match["matched_skills"]:
                    st.markdown(f"**Skills you already have:** {', '.join(match['matched_skills'])}")

                if i == 0:
                    with st.spinner("Generating your personalized roadmap..."):
                        roadmap = generate_personalized_roadmap(
                            match, st.session_state["all_skills"], st.session_state["interests"]
                        )
                    st.markdown("**Personalized roadmap:**")
                    st.markdown(roadmap)
                else:
                    with st.expander("Show baseline learning path"):
                        for step_i, step in enumerate(match["learning_path"], 1):
                            st.write(f"{step_i}. {step}")

# ---------- Tab 2: Progress Tracker ----------
with tab_progress:
    st.header("Log your skill progress")
    st.caption("Log a skill and your proficiency (1-5) any time you practice or complete a course. "
               "This builds a timeline you can show growth from over the semester.")

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        skill_to_log = st.text_input("Skill", placeholder="e.g. python")
    with col2:
        proficiency = st.slider("Proficiency (1 = beginner, 5 = advanced)", 1, 5, 2)
    with col3:
        st.write("")
        st.write("")
        if st.button("Log progress"):
            if skill_to_log.strip():
                db.log_progress(user_id, skill_to_log, proficiency)
                st.success(f"Logged {skill_to_log} at level {proficiency}")
            else:
                st.warning("Enter a skill name first.")

    st.divider()
    history = db.get_progress_history(user_id)

    if not history:
        st.info("No progress logged yet. Log your first skill above.")
    else:
        by_skill = defaultdict(list)
        for entry in history:
            by_skill[entry["skill"]].append(entry)

        st.subheader("Progress over time")
        chart_data = {}
        for skill, entries in by_skill.items():
            for entry in entries:
                date = entry["logged_at"][:10]
                chart_data.setdefault(date, {})[skill] = entry["proficiency"]

        import pandas as pd
        df = pd.DataFrame.from_dict(chart_data, orient="index").sort_index()
        df = df.ffill()
        st.line_chart(df)

        st.subheader("Latest levels")
        latest = {skill: entries[-1]["proficiency"] for skill, entries in by_skill.items()}
        cols = st.columns(min(len(latest), 4) or 1)
        for i, (skill, level) in enumerate(latest.items()):
            with cols[i % len(cols)]:
                st.metric(skill.title(), f"{level}/5")

# ---------- Tab 3: History ----------
with tab_history:
    st.header("Your recommendation history")
    recs = db.get_recommendation_history(user_id)
    if not recs:
        st.info("No recommendations generated yet — check the first tab.")
    else:
        import pandas as pd
        df = pd.DataFrame(recs)
        df["match_score"] = (df["match_score"] * 100).round(1).astype(str) + "%"
        df.columns = ["Career", "Match Score", "Date"]
        st.dataframe(df, use_container_width=True, hide_index=True)
