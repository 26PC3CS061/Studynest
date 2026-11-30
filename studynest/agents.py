from datetime import datetime


class Tracker:
    """Builds a summary of study sessions for other parts of the app."""

    def __init__(self, database):
        self.db = database

    def summary(self):
        grouped = {}
        for row in self.db.get_sessions():
            key = (row["subject"], row["topic"])
            if key not in grouped:
                grouped[key] = {**row, "minutes_total": 0, "session_count": 0}
            grouped[key]["minutes_total"] += row["minutes"]
            grouped[key]["session_count"] += 1
        return list(grouped.values())


class Predictor:
    """Ranks topics for revision using a transparent heuristic."""

    def __init__(self, tracker):
        self.tracker = tracker

    def priorities(self):
        now = datetime.now()
        ranked = []
        for item in self.tracker.summary():
            try:
                last = datetime.fromisoformat(item["created_at"])
                days = max(0, (now - last).days)
            except (ValueError, TypeError):
                days = 0
            score = (6 - int(item["confidence"])) * 2 + min(days, 21) / 3
            ranked.append({**item, "days_ago": days, "priority_score": round(score, 1)})
        return sorted(ranked, key=lambda x: x["priority_score"], reverse=True)


class Tutor:
    def __init__(self, ai, tracker, predictor):
        self.ai, self.tracker, self.predictor = ai, tracker, predictor

    def answer(self, question, notes=""):
        clean_notes = notes[:15000].strip() if notes else "(none)"
        prompt = (
            f"Student question:\n{question}\n\nProgress:\n{self.tracker.summary()}\n\n"
            f"Revision shortlist:\n{self.predictor.priorities()[:5]}\n\n"
            f"Uploaded notes:\n{clean_notes}"
        )
        return self.ai.generate(
            "You are a supportive tutor. Explain clearly with examples. Don't claim "
            "uploaded notes contain things they don't. Separate additional context "
            "from note-based facts.",
            prompt,
        )

    def create_quiz(self, subject, topic, count, difficulty, notes=""):
        clean_notes = notes[:15000].strip() if notes else "(none)"
        prompt = (
            f"Subject: {subject}\nTopic: {topic}\nDifficulty: {difficulty}\nCount: {count}\n"
            f"Notes:\n{clean_notes}\nReturn ONLY a JSON array. Each object must have "
            "question, options (4 strings), answer (exact option text), and explanation."
        )
        return self.ai.generate("Create clear, accurate educational MCQs. Output valid JSON only.", prompt)

    def create_cards(self, subject, topic, count, notes=""):
        clean_notes = notes[:15000].strip() if notes else "(none)"
        prompt = (
            f"Subject: {subject}\nTopic: {topic}\nCount: {count}\nNotes:\n{clean_notes}\n"
            "Return ONLY JSON array of objects with question and answer keys."
        )
        return self.ai.generate("Make concise active-recall flashcards. Output valid JSON only.", prompt)

    def study_plan(self, topics, minutes, days):
        prompt = (
            f"Topics:\n{topics}\nTime per day: {minutes} minutes\nDays: {days}\n"
            "Create a realistic day-by-day table with breaks, practice, revision, and buffer time."
        )
        return self.ai.generate("You are a practical study planner. Avoid overloaded schedules.", prompt)
