import json
import re


class AIClient:
    """Offline study generator that requires no API keys or external services."""

    def __init__(self):
        self.mode = "offline-local"

    def generate(self, instructions: str, prompt: str) -> str:
        lower_inst = instructions.lower()
        if "mcqs" in lower_inst or ("json array" in prompt.lower() and "options" in prompt.lower()):
            return self._build_quiz_json(prompt)
        if "flashcards" in lower_inst or ("question" in prompt.lower() and "answer" in prompt.lower() and "json" in prompt.lower()):
            return self._build_flashcards_json(prompt)
        if "study planner" in lower_inst or "time per day:" in prompt.lower():
            return self._build_study_plan(prompt)
        return self._build_tutor_response(prompt)

    def _extract_field(self, text: str, label: str, default: str = "") -> str:
        match = re.search(rf"^{re.escape(label)}:\s*(.+)$", text, flags=re.MULTILINE)
        return match.group(1).strip() if match else default

    def _extract_section(self, text: str, header: str) -> str:
        pattern = rf"{re.escape(header)}:\n(.*?)(?=\n[A-Z][A-Za-z ]+:\n|\Z)"
        match = re.search(pattern, text, flags=re.DOTALL)
        return match.group(1).strip() if match else ""

    def _extract_sentences(self, text: str, limit: int = 6) -> list[str]:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned:
            return []
        parts = re.split(r"(?<=[.!?])\s+", cleaned)
        sentences = [p.strip() for p in parts if len(p.strip()) > 25]
        return sentences[:limit]

    def _build_tutor_response(self, prompt: str) -> str:
        question = self._extract_section(prompt, "Student question") or prompt.strip()
        notes = self._extract_section(prompt, "Uploaded notes")

        lines = [
            f"### Offline Study Guide: {question}",
            "",
            "**Core breakdown:**",
            f"- **Goal:** Break *{question}* into clear definitions, how it works step-by-step, and one concrete example.",
            "- **How to study it actively:** Explain the concept out loud in 3 sentences without looking at your notes, then test yourself on edge cases.",
            "- **Example check:** Trace a small input by hand and verify both normal behavior and boundary conditions.",
        ]

        if notes and notes != "(none)":
            note_sentences = self._extract_sentences(notes, limit=4)
            lines.extend(["", "**From your uploaded notes:**"])
            if note_sentences:
                for s in note_sentences:
                    lines.append(f"- {s}")
            else:
                lines.append(f"- {notes[:300].strip()}")

        lines.extend([
            "",
            "**Quick practice prompt:** Write down one real-world use case and one common mistake for this topic.",
        ])
        return "\n".join(lines)

    def _build_quiz_json(self, prompt: str) -> str:
        subject = self._extract_field(prompt, "Subject", "General Studies")
        topic = self._extract_field(prompt, "Topic", "Core Concepts")
        difficulty = self._extract_field(prompt, "Difficulty", "Medium")
        count_raw = self._extract_field(prompt, "Count", "5")
        notes = self._extract_section(prompt, "Notes")

        try:
            count = max(1, min(15, int(re.search(r"\d+", count_raw).group())))
        except Exception:
            count = 5

        note_snippets = self._extract_sentences(notes, limit=count)
        templates = [
            (
                f"[{difficulty}] Which approach best builds mastery of '{topic}' in {subject}?",
                [
                    "Practicing active recall and solving small problems step-by-step",
                    "Rereading passively without testing understanding",
                    "Skipping edge cases and definitions until exam day",
                    "Memorizing wording without knowing when to apply it",
                ],
                "Practicing active recall and solving small problems step-by-step",
                f"Active recall and hands-on practice reinforce retention of {topic} in {subject}.",
            ),
            (
                f"[{difficulty}] What is the best first step when reviewing a new concept in {topic}?",
                [
                    "Identify the core definition, inputs/outputs, and a simple example",
                    "Jump straight to the hardest edge cases without basics",
                    "Avoid writing any notes or summaries",
                    "Study only one minute before moving on permanently",
                ],
                "Identify the core definition, inputs/outputs, and a simple example",
                "Starting with core definitions and a simple example creates a strong mental model.",
            ),
            (
                f"[{difficulty}] How should you use your revision shortlist for {subject}?",
                [
                    "Prioritize topics with lower confidence or longer time since review",
                    "Only review topics you already know with 5/5 confidence",
                    "Ignore dates and confidence ratings completely",
                    "Review every topic once a month regardless of difficulty",
                ],
                "Prioritize topics with lower confidence or longer time since review",
                "Spaced review focused on low-confidence or older topics improves long-term recall.",
            ),
            (
                f"[{difficulty}] When checking your understanding of {topic}, what confirms you are ready?",
                [
                    "Explaining the idea clearly and solving unseen variations accurately",
                    "Recognizing terms only when looking at the answer key",
                    "Finishing quickly by guessing options",
                    "Skipping review of missed questions",
                ],
                "Explaining the idea clearly and solving unseen variations accurately",
                "Being able to apply a concept to fresh examples shows genuine understanding.",
            ),
            (
                f"[{difficulty}] Why include short breaks during a {subject} study block?",
                [
                    "To prevent mental fatigue and consolidate what was just studied",
                    "To make study sessions take twice as long for no reason",
                    "To replace active practice entirely",
                    "To avoid tracking progress",
                ],
                "To prevent mental fatigue and consolidate what was just studied",
                "Short breaks help maintain focus and reduce cognitive fatigue.",
            ),
        ]

        questions = []
        for i in range(count):
            if i < len(note_snippets):
                snippet = note_snippets[i]
                correct = snippet[:110]
                questions.append({
                    "question": f"[{difficulty}] Based on your notes for {topic}, which statement is included?",
                    "options": [
                        correct,
                        f"Ignore {topic} completely and focus on unrelated chapters",
                        "Delete all practice exercises and examples",
                        "Treat every assumption as guaranteed without verification",
                    ],
                    "answer": correct,
                    "explanation": f"Extracted directly from your uploaded notes on {topic}.",
                })
            else:
                q_text, opts, ans, exp = templates[i % len(templates)]
                questions.append({
                    "question": q_text,
                    "options": opts,
                    "answer": ans,
                    "explanation": exp,
                })

        return json.dumps(questions)

    def _build_flashcards_json(self, prompt: str) -> str:
        subject = self._extract_field(prompt, "Subject", "General Studies")
        topic = self._extract_field(prompt, "Topic", "Key Ideas")
        count_raw = self._extract_field(prompt, "Count", "8")
        notes = self._extract_section(prompt, "Notes")

        try:
            count = max(1, min(20, int(re.search(r"\d+", count_raw).group())))
        except Exception:
            count = 8

        note_sentences = self._extract_sentences(notes, limit=count)
        cards = []

        for i in range(count):
            if i < len(note_sentences):
                sent = note_sentences[i]
                cards.append({
                    "question": f"{subject} — {topic} (Note #{i + 1}): Summarize this key point in your own words.",
                    "answer": sent,
                })
            else:
                cards.append({
                    "question": f"{subject} — {topic}: State core principle #{i + 1} and give one example.",
                    "answer": (
                        f"Core principle #{i + 1} for {topic} ({subject}): define the rule clearly, "
                        "trace one concrete example, and note one common pitfall."
                    ),
                })

        return json.dumps(cards)

    def _build_study_plan(self, prompt: str) -> str:
        topics_raw = self._extract_section(prompt, "Topics")
        minutes_raw = self._extract_field(prompt, "Time per day", "90 minutes")
        days_raw = self._extract_field(prompt, "Days", "7")

        try:
            daily_mins = max(30, int(re.search(r"\d+", minutes_raw).group()))
        except Exception:
            daily_mins = 90

        try:
            days = max(1, min(30, int(re.search(r"\d+", days_raw).group())))
        except Exception:
            days = 7

        topic_items = [line.strip("-•* \t") for line in topics_raw.splitlines() if line.strip()]
        if not topic_items:
            topic_items = ["Core concepts & revision"]

        learn_mins = max(15, int(daily_mins * 0.45))
        practice_mins = max(10, int(daily_mins * 0.30))
        review_mins = max(5, daily_mins - learn_mins - practice_mins - 10)
        break_mins = max(5, daily_mins - (learn_mins + practice_mins + review_mins))

        lines = [
            f"### {days}-Day Study Plan ({daily_mins} min/day)",
            "",
            "| Day | Focus Topic | Learn | Practice | Revision & Buffer |",
            "| --- | --- | --- | --- | --- |",
        ]

        for day in range(1, days + 1):
            focus = topic_items[(day - 1) % len(topic_items)]
            lines.append(
                f"| Day {day} | {focus} | {learn_mins} min | {practice_mins} min | {review_mins + break_mins} min (incl. break) |"
            )

        lines.extend([
            "",
            "- **Tip:** Keep the last 10–15 minutes of each session for flashcards or logging your confidence rating.",
        ])
        return "\n".join(lines)
