import json
import pandas as pd
import streamlit as st
from studynest import database as db
from studynest.ai import AIClient
from studynest.agents import Tracker, Predictor, Tutor
from studynest.pdf_utils import extract_text

st.set_page_config(page_title="StudyNest", page_icon="📚", layout="wide")
db.init_db()
st.title("📚 StudyNest")
st.caption("A study workspace for planning, practice, and progress (offline mode — no API key required).")


@st.cache_resource
def create_services():
    ai = AIClient()
    tracker = Tracker(db)
    predictor = Predictor(tracker)
    return tracker, predictor, Tutor(ai, tracker, predictor)


page = st.sidebar.radio("Menu", ["Overview", "Tutor", "PDF Notes", "Quiz", "Flashcards", "Planner", "Study Log"])
st.sidebar.caption("Tracker · Predictor · Offline Tutor")
tracker, predictor, tutor = create_services()

sessions = db.get_sessions()
topics = tracker.summary()
notes = st.session_state.get("pdf_notes", "")


def parse_list(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    start, end = raw.find("["), raw.rfind("]")
    if start < 0 or end < start:
        raise ValueError("Couldn't find JSON list in generated response.")
    value = json.loads(raw[start : end + 1])
    if not isinstance(value, list):
        raise ValueError("Expected a JSON list.")
    return value


if page == "Overview":
    st.subheader("Your progress")
    total_minutes = sum(r["minutes"] for r in sessions)
    average = sum(r["confidence"] for r in topics) / len(topics) if topics else 0
    cols = st.columns(4)
    cols[0].metric("Topics", len(topics))
    cols[1].metric("Sessions", len(sessions))
    cols[2].metric("Time", f"{total_minutes // 60}h {total_minutes % 60}m")
    cols[3].metric("Confidence", f"{average:.1f}/5" if topics else "—")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Latest sessions")
        if sessions:
            st.dataframe(
                pd.DataFrame(sessions[:8])[["subject", "topic", "minutes", "confidence", "created_at"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No sessions logged yet.")
    with right:
        st.markdown("#### Revision shortlist")
        ranked = predictor.priorities() if predictor else []
        if ranked:
            st.dataframe(
                pd.DataFrame(ranked[:6])[["subject", "topic", "confidence", "days_ago", "priority_score"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Log some topics to see a revision shortlist.")
    results = db.get_quiz_attempts()
    if results:
        st.markdown("#### Quiz history")
        frame = pd.DataFrame(results)
        frame["percent"] = (frame.score / frame.total * 100).round(1)
        st.bar_chart(frame.set_index("topic")["percent"])

elif page == "Tutor":
    st.subheader("Ask a question")
    question = st.text_area("Question", height=120, placeholder="Explain recursion using a simple example...")
    if st.button("Get help", type="primary"):
        if question.strip():
            with st.spinner("Working on an explanation..."):
                try:
                    st.markdown(tutor.answer(question, notes))
                except Exception as e:
                    st.error(str(e))
        else:
            st.warning("Type a question first.")

elif page == "PDF Notes":
    st.subheader("Your notes")
    st.caption("Text-based PDFs supported. Scanned pages need OCR.")
    upload = st.file_uploader("Upload PDF", type=["pdf"])
    if upload:
        text, warning = extract_text(upload)
        if warning:
            st.warning(warning)
        if text:
            st.session_state["pdf_notes"] = text
            st.session_state["pdf_name"] = upload.name
            st.success(f"Loaded {upload.name}")
    if notes:
        with st.expander("Text preview"):
            st.text(notes[:3500])
        prompt = st.text_area("Ask about these notes", "Summarize into revision bullets.")
        if st.button("Analyze notes", type="primary"):
            with st.spinner("Reading notes..."):
                try:
                    st.markdown(tutor.answer(prompt, notes))
                except Exception as e:
                    st.error(str(e))

elif page == "Quiz":
    st.subheader("Quiz builder")
    c1, c2 = st.columns(2)
    subject = c1.text_input("Subject", "Computer Science")
    topic = c2.text_input("Topic", "Python basics")
    count = st.slider("Number of questions", 3, 10, 5)
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    source = st.radio("Content source", ["General topic", "Uploaded PDF"])
    quiz_notes = notes if source == "Uploaded PDF" else ""
    if source == "Uploaded PDF" and not notes:
        st.info("Load notes on the PDF Notes page first.")
    if st.button("Generate quiz", type="primary"):
        if source == "Uploaded PDF" and not notes:
            st.warning("No PDF notes loaded.")
        elif subject.strip() and topic.strip():
            with st.spinner("Making questions..."):
                try:
                    st.session_state["quiz"] = {
                        "subject": subject,
                        "topic": topic,
                        "questions": parse_list(tutor.create_quiz(subject, topic, count, difficulty, quiz_notes)),
                    }
                except Exception as e:
                    st.error(f"Quiz generation failed: {e}")
    quiz = st.session_state.get("quiz")
    if quiz:
        with st.form("quiz_submit"):
            choices = []
            for i, q in enumerate(quiz["questions"]):
                st.markdown(f"**{i + 1}. {q['question']}**")
                choices.append(st.radio("Answer", q["options"], index=None, key=f"choice_{i}"))
            submitted = st.form_submit_button("Check answers")
        if submitted:
            score = 0
            for choice, q in zip(choices, quiz["questions"]):
                ok = choice == q["answer"]
                score += int(ok)
                st.success("Correct!") if ok else st.error(f"Answer: {q['answer']}")
                if q.get("explanation"):
                    st.caption(q["explanation"])
            st.metric("Score", f"{score}/{len(quiz['questions'])}")
            db.add_quiz_attempt(quiz["subject"], quiz["topic"], score, len(quiz["questions"]))

elif page == "Flashcards":
    st.subheader("Flashcard maker")
    subject = st.text_input("Subject", "Computer Science")
    topic = st.text_input("Topic", "Data structures")
    count = st.slider("Cards", 3, 15, 8)
    use_notes = st.checkbox("Use uploaded PDF notes")
    card_notes = notes if use_notes else ""
    if st.button("Generate cards", type="primary"):
        if use_notes and not notes:
            st.warning("Upload notes first.")
        else:
            with st.spinner("Creating flashcards..."):
                try:
                    cards = parse_list(tutor.create_cards(subject, topic, count, card_notes))
                    db.add_flashcards(subject, cards)
                    st.success(f"Saved {len(cards)} cards.")
                except Exception as e:
                    st.error(str(e))
    cards = db.get_flashcards()
    if cards:
        filtered_subject = st.selectbox("Filter", ["All"] + sorted(set(c["subject"] for c in cards)))
        visible = cards if filtered_subject == "All" else [c for c in cards if c["subject"] == filtered_subject]
        idx = st.number_input("Card number", 1, len(visible), 1)
        card = visible[int(idx) - 1]
        st.info(card["question"])
        if st.toggle("Reveal answer", key=f"reveal_{card['id']}"):
            st.success(card["answer"])
    else:
        st.info("No cards saved.")

elif page == "Planner":
    st.subheader("Plan your week")
    topic_list = st.text_area("Subjects and topics", placeholder="C programming: arrays, pointers\nMaths: matrices")
    a, b = st.columns(2)
    minutes = a.slider("Daily study time (minutes)", 30, 240, 90, 15)
    days = b.slider("Plan length", 1, 14, 7)
    if st.button("Build plan", type="primary"):
        if topic_list.strip():
            with st.spinner("Creating plan..."):
                try:
                    st.markdown(tutor.study_plan(topic_list, minutes, days))
                except Exception as e:
                    st.error(str(e))
    st.markdown("#### Add timetable item")
    with st.form("task_form"):
        date = st.date_input("Date")
        time = st.time_input("Start time")
        duration = st.number_input("Duration (minutes)", 10, 240, 45, 5)
        subj = st.text_input("Subject")
        top = st.text_input("Topic")
        save = st.form_submit_button("Save task")
    if save:
        if subj.strip() and top.strip():
            db.add_task(date, time, int(duration), subj, top)
            st.success("Task saved.")
        else:
            st.warning("Subject and topic are required.")
    for task in db.get_tasks():
        label = f"{task['study_date']} · {task['start_time']} · {task['subject']} / {task['topic']} ({task['minutes']} min)"
        done = st.checkbox(label, bool(task["completed"]), key=f"task_{task['id']}")
        if done != bool(task["completed"]):
            db.set_task_done(task["id"], done)

elif page == "Study Log":
    st.subheader("Log a study session")
    with st.form("log_form"):
        subject = st.text_input("Subject")
        topic = st.text_input("Topic")
        minutes = st.number_input("Minutes studied", 1, 600, 30)
        confidence = st.slider("Confidence", 1, 5, 3)
        notes_entry = st.text_area("Notes")
        save = st.form_submit_button("Save", type="primary")
    if save:
        if subject.strip() and topic.strip():
            db.add_session(subject, topic, int(minutes), confidence, notes_entry)
            st.success("Session saved.")
            st.rerun()
        else:
            st.warning("Enter both subject and topic.")
    if sessions:
        st.dataframe(pd.DataFrame(sessions), use_container_width=True, hide_index=True)
    else:
        st.caption("Your history will appear here.")
    results = db.get_quiz_attempts()
    if results:
        st.markdown("#### Quiz attempts")
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)

st.divider()
st.caption("StudyNest · Personal learning project")
