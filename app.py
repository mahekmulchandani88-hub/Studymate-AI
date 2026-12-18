import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── API KEY (must be set BEFORE importing the agent) ──────────
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    try:
        api_key = st.secrets["OPENROUTER_API_KEY"]
    except Exception:
        api_key = None

if not api_key:
    st.error("OPENROUTER_API_KEY not found. Add it to your .env file or Streamlit secrets.")
    st.stop()

os.environ["OPENROUTER_API_KEY"] = api_key

from agent.graph import build_graph, MAX_ROUNDS
from agent.tools import (
    llm as ask,
    load_pdf_text,
    chunk_text,
    build_index,
    retrieve_from_pdf,
)
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(
    page_title="StudyMate AI",
    page_icon="📚",
    layout="wide"
)

agent_app = build_graph()

# ── LANDING PAGE ──────────────────────────────
if "started" not in st.session_state:
    st.session_state.started = False

if not st.session_state.started:
    st.markdown("<br><br>", unsafe_allow_html=True)

    st.markdown("<h1 style='text-align:center; font-size:3.5rem;'>📚 StudyMate AI</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; font-size:1.2rem; color:gray;'>Your personal AI-powered study companion</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 1, 2])
    with col2:
        if st.button("🚀 Let's Get Started", use_container_width=True):
            st.session_state.started = True
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    st.markdown("<h3 style='text-align:center;'>Everything you need to study smarter</h3>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("🤖 **Study Agent**\n\nGive it your PDFs and a goal. It plans, finds resources, quizzes you, and re-plans.")
    with col2:
        st.info("📄 **PDF Chat**\n\nUpload any PDF and ask questions. Answers come from the most relevant parts of your document.")
    with col3:
        st.info("🎥 **YouTube Summarizer**\n\nPaste any YouTube link and get a bullet point summary instantly.")

    st.markdown("<br>", unsafe_allow_html=True)

    col4, col5, col6 = st.columns(3)
    with col4:
        st.success("🗒️ **Smart Notes & Flashcards**\n\nAuto-generate revision notes and Q&A flashcards from any PDF.")
    with col5:
        st.success("❓ **Quiz Generator**\n\nCreate MCQ quizzes with scoring from any uploaded PDF.")
    with col6:
        st.success("🧠 **Mind Map**\n\nVisual concept breakdown of any topic with subtopics.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    st.markdown("<h3 style='text-align:center;'>How it works</h3>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.warning("**Step 1 — Upload** 📤\n\nUpload your PDFs and set a goal")
    with col2:
        st.warning("**Step 2 — Plan** 🎯\n\nThe agent builds a day-by-day schedule")
    with col3:
        st.warning("**Step 3 — Improve** 🎓\n\nTake quizzes; it re-plans around your weak topics")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()
    st.markdown("<p style='text-align:center; color:gray;'>Built with Python · Streamlit · LangGraph · Open Source AI</p>", unsafe_allow_html=True)
    st.stop()

# ── SIDEBAR ───────────────────────────────────
with st.sidebar:
    st.markdown("# 📚 StudyMate AI")
    st.markdown("*Your AI study companion*")
    st.divider()
    st.markdown("**✨ Features**")
    st.markdown("🤖 Study Agent")
    st.markdown("📄 PDF Chat")
    st.markdown("🎥 YouTube Summary")
    st.markdown("🗒️ Notes & Flashcards")
    st.markdown("❓ Quiz Generator")
    st.markdown("💡 Topic Explainer")
    st.markdown("🧠 Mind Map")
    st.divider()
    st.markdown("*Built with Python + Streamlit + LangGraph*")
    st.markdown("*Powered by Open Source AI*")
    if st.button("🏠 Back to Home"):
        st.session_state.started = False
        st.rerun()

# ── TABS ──────────────────────────────────────
tab0, tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🤖 Study Agent",
    "📄 PDF Chat",
    "🎥 YouTube Summarizer",
    "🗒️ Notes & Flashcards",
    "❓ Quiz",
    "💡 Topic Explainer",
    "🧠 Mind Map"
])

# ── TAB 0 - STUDY AGENT ───────────────────────
with tab0:
    st.title("🤖 Study Agent")
    st.write("Give me your material and a goal. I'll plan, find resources, quiz you, and re-plan.")

    if "agent_state" not in st.session_state:
        st.session_state.agent_state = None

    files = st.file_uploader("Upload study PDFs", type="pdf",
                             accept_multiple_files=True, key="agent_pdfs")
    goal = st.text_input("Your goal", placeholder="e.g. Prepare for my DSP exam")
    days = st.slider("Days until exam", 3, 30, 14)

    if st.button("🚀 Start Agent", use_container_width=True):
        if not files or not goal:
            st.warning("Upload at least one PDF and enter a goal.")
        else:
            texts = []
            for f in files:
                t = load_pdf_text(f)
                if len(t.strip()) < 500:
                    st.warning(f"⚠️ '{f.name}' has very little readable text (it may be scanned or image-based), so it may be mostly ignored.")
                texts.append(t)
            text = "\n".join(texts)
            if not text.strip():
                st.error("Could not read any text from these PDFs (they may be scanned images).")
            else:
                with st.spinner("Agent is working..."):
                    try:
                        st.session_state.agent_state = agent_app.invoke({
                            "pdf_text": text,
                            "goal": goal,
                            "deadline_days": days,
                            "round": 0,
                            "scores": {},
                            "weak_topics": [],
                            "log": []
                        })
                    except Exception as e:
                        st.error(f"Agent failed: {e}")

    s = st.session_state.agent_state
    if s:
        with st.expander("🧾 Agent activity log", expanded=True):
            for line in s.get("log", []):
                st.write(line)

        st.subheader("🗓️ Study schedule")
        for day, topics in s.get("schedule", {}).items():
            if isinstance(topics, list):
                topics = ", ".join(str(t) for t in topics)
            st.write(f"**{day}:** {topics}")

        if s.get("resources"):
            st.subheader("🔎 Resources")
            for topic_name, links in s["resources"].items():
                for l in links:
                    st.markdown(f"- **{topic_name}**: [{l['title']}]({l['url']})")

        if s.get("scores"):
            st.subheader("📊 Topic scores")
            for t, sc in s["scores"].items():
                st.progress(float(sc), text=f"{t}: {int(sc * 100)}%")

        if s.get("status") == "mastered":
            st.balloons()
            st.success("All topics are above the pass mark. You're ready!")
        elif s.get("status") == "needs_revision" and s.get("round", 0) >= MAX_ROUNDS:
            st.warning(
                f"Reached the maximum of {MAX_ROUNDS} rounds. "
                "Follow the revision sessions in your schedule, then start a new run."
            )
        elif s.get("quiz"):
            st.subheader(f"❓ Quiz (round {s.get('round', 0) + 1})")
            answers = {}
            for i, q in enumerate(s["quiz"]):
                st.info(f"**{q['topic']}**: {q['question']}")
                opts = [f"{k}) {v}" for k, v in q["options"].items()]
                choice = st.radio(
                    f"Answer for question {i + 1}", opts, index=None,
                    key=f"aq{i}_r{s.get('round', 0)}",
                    label_visibility="collapsed"
                )
                answers[i] = choice[0] if choice else None

            if st.button("✅ Submit answers", use_container_width=True):
                if None in answers.values():
                    st.warning("Answer all questions first.")
                else:
                    s["quiz_answers"] = answers
                    with st.spinner("Grading and re-planning..."):
                        try:
                            st.session_state.agent_state = agent_app.invoke(s)
                        except Exception as e:
                            st.error(f"Agent failed: {e}")
                    st.rerun()

# ── TAB 1 - PDF CHAT (now uses retrieval) ─────
with tab1:
    st.title("📄 PDF Chat")
    st.write("Upload a PDF and ask questions about it!")

    uploaded_file = st.file_uploader("Upload a PDF", type="pdf", key="pdf_chat")

    if uploaded_file is not None:
        pdf_text = load_pdf_text(uploaded_file)
        chunks = chunk_text(pdf_text)

        if not chunks:
            st.error("Could not read any text from this PDF (it may be a scanned image).")
        else:
            index = build_index(chunks)
            st.success(f"✅ PDF loaded! Split into {len(chunks)} searchable chunks.")

            user_question = st.text_input("Ask a question about your PDF:")
            ask_clicked = st.button("🤖 Ask AI", key="ask_pdf")

            if ask_clicked and user_question:
                context = retrieve_from_pdf(index, user_question, k=4)
                prompt = f"""You are a study assistant.
Use ONLY the following excerpts from the document to answer the question.
If the answer is not in the excerpts, say so.

Excerpts:
{context}

Question: {user_question}

Answer clearly and simply for a student."""

                with st.spinner("AI is thinking..."):
                    try:
                        answer = ask(prompt)
                        st.divider()
                        st.subheader("💬 Answer")
                        st.write(answer)
                        with st.expander("📎 Source excerpts used"):
                            st.text(context)
                    except Exception as e:
                        st.error(f"❌ Something went wrong: {e}")

# ── TAB 2 - YOUTUBE ───────────────────────────
with tab2:
    st.title("🎥 YouTube Summarizer")
    st.write("Paste any YouTube link and get an instant AI summary!")

    youtube_link = st.text_input("Paste YouTube link:")
    summarize_clicked = st.button("▶️ Summarize Video", key="summarize_yt")

    if summarize_clicked and youtube_link:
        video_id = None
        if "v=" in youtube_link:
            video_id = youtube_link.split("v=")[1].split("&")[0]
        elif "youtu.be/" in youtube_link:
            video_id = youtube_link.split("youtu.be/")[1].split("?")[0]
        else:
            st.error("❌ Invalid YouTube link. Please paste a proper YouTube URL.")

        if video_id:
            try:
                ytt_api = YouTubeTranscriptApi()
                transcript = ytt_api.fetch(video_id)
                full_text = " ".join([item.text for item in transcript])

                prompt = f"""Summarize this YouTube video transcript for a student.
Give a 5 bullet point summary and 3 key takeaways.

Transcript:
{full_text[:4000]}"""

                with st.spinner("Summarizing video..."):
                    summary = ask(prompt)
                    st.divider()
                    st.subheader("📋 Summary")
                    st.write(summary)
            except Exception:
                st.error("❌ Could not fetch transcript. Try a different video.")

# ── TAB 3 - NOTES & FLASHCARDS ────────────────
with tab3:
    st.title("🗒️ Notes & Flashcards")
    st.write("Upload a PDF and get notes or flashcards!")

    uploaded_file3 = st.file_uploader("Upload a PDF", type="pdf", key="pdf_tools")

    if uploaded_file3 is not None:
        pdf_text3 = load_pdf_text(uploaded_file3)
        st.success("✅ PDF loaded!")

        col1, col2 = st.columns(2)
        with col1:
            notes_clicked = st.button("📝 Generate Notes", key="notes_btn", use_container_width=True)
        with col2:
            cards_clicked = st.button("🃏 Generate Flashcards", key="cards_btn", use_container_width=True)

        if notes_clicked:
            prompt = f"""Create well-structured study notes from this document.
Format with clear headings and key points.
Make it easy for a student to revise from.

Document:
{pdf_text3[:4000]}"""

            with st.spinner("Generating notes..."):
                try:
                    notes = ask(prompt)
                    st.divider()
                    st.subheader("📝 Study Notes")
                    st.write(notes)
                except Exception as e:
                    st.error(f"❌ Something went wrong: {e}")

        if cards_clicked:
            prompt = f"""Create 8 flashcards from this document.
Use exactly this format:
Q: question here
A: answer here

Document:
{pdf_text3[:4000]}"""

            with st.spinner("Generating flashcards..."):
                try:
                    response_text = ask(prompt)
                    st.divider()
                    st.subheader("🃏 Flashcards — click to reveal answer")
                    cards = response_text.split("Q:")
                    for card in cards[1:]:
                        parts = card.split("A:")
                        question = parts[0].strip()
                        answer = parts[1].strip() if len(parts) > 1 else ""
                        with st.expander(f"❓ {question}"):
                            st.success(f"✅ **Answer:** {answer}")
                except Exception as e:
                    st.error(f"❌ Something went wrong: {e}")

# ── TAB 4 - QUIZ ──────────────────────────────
with tab4:
    st.title("❓ Quiz Generator")
    st.write("Upload a PDF and test your knowledge!")

    if "quiz_data" not in st.session_state:
        st.session_state.quiz_data = None
    if "user_answers" not in st.session_state:
        st.session_state.user_answers = {}

    uploaded_file4 = st.file_uploader("Upload a PDF", type="pdf", key="pdf_quiz")

    if uploaded_file4 is not None:
        pdf_text4 = load_pdf_text(uploaded_file4)
        st.success("✅ PDF loaded!")

        if st.button("🎯 Generate Quiz", key="gen_quiz", use_container_width=True):
            prompt = f"""Create 5 multiple choice questions from this document.
Use EXACTLY this format:

Q1: Question here?
A) option one
B) option two
C) option three
D) option four
Answer: A

Document:
{pdf_text4[:4000]}"""

            with st.spinner("Generating quiz..."):
                try:
                    quiz_text = ask(prompt)
                except Exception as e:
                    quiz_text = ""
                    st.error(f"❌ Something went wrong: {e}")

            questions = []
            blocks = quiz_text.split("Q")
            for block in blocks[1:]:
                lines = block.strip().split("\n")
                lines = [l for l in lines if l.strip()]
                if not lines:
                    continue
                question = lines[0].split(":", 1)[1].strip() if ":" in lines[0] else lines[0]
                options = {}
                correct = ""
                for line in lines[1:]:
                    line = line.strip()
                    if line.startswith("A)"):
                        options["A"] = line[2:].strip()
                    elif line.startswith("B)"):
                        options["B"] = line[2:].strip()
                    elif line.startswith("C)"):
                        options["C"] = line[2:].strip()
                    elif line.startswith("D)"):
                        options["D"] = line[2:].strip()
                    elif line.startswith("Answer:"):
                        correct = line.split(":")[1].strip()[:1]
                if question and options:
                    questions.append({
                        "question": question,
                        "options": options,
                        "correct": correct
                    })
            st.session_state.quiz_data = questions
            st.session_state.user_answers = {}

        if st.session_state.quiz_data:
            st.divider()
            st.subheader("📝 Answer all questions then submit:")
            for i, q in enumerate(st.session_state.quiz_data):
                st.info(f"**Q{i+1}: {q['question']}**")
                options_list = [f"{k}) {v}" for k, v in q['options'].items()]
                answer = st.radio(f"Answer for Q{i+1}", options_list, key=f"q{i}",
                                  label_visibility="collapsed")
                st.session_state.user_answers[i] = answer[0]
                st.write("")

            if st.button("✅ Submit Quiz", key="submit_quiz", use_container_width=True):
                score = 0
                st.divider()
                st.subheader("📊 Results")
                for i, q in enumerate(st.session_state.quiz_data):
                    if st.session_state.user_answers.get(i) == q['correct']:
                        score += 1
                        st.success(f"Q{i+1}: ✅ Correct!")
                    else:
                        st.error(f"Q{i+1}: ❌ Wrong! Correct answer was {q['correct']}")
                st.divider()
                total = len(st.session_state.quiz_data)
                col1, col2 = st.columns(2)
                col1.metric("Your Score", f"{score} / {total}")
                col2.metric("Percentage", f"{int(score/total*100)}%")
                if score == total:
                    st.balloons()
                    st.success("🏆 Perfect score! Outstanding!")
                elif score >= total * 0.6:
                    st.success("💪 Good job! Keep studying.")
                else:
                    st.warning("📚 Keep practicing! You'll get better.")

# ── TAB 5 - TOPIC EXPLAINER ───────────────────
with tab5:
    st.title("💡 Topic Explainer")
    st.write("Type any topic and get a clear explanation!")

    topic = st.text_input("Enter a topic:", key="explain_topic_input",
                          placeholder="e.g. Machine Learning, Photosynthesis, Gravity...")

    col1, col2 = st.columns(2)
    with col1:
        style = st.selectbox("How do you want it explained?", [
            "Simple (like I'm 10 years old)",
            "Detailed (in depth explanation)",
            "Analogy (using a real life example)",
            "Bullet Points (key facts only)"
        ])
    with col2:
        level = st.selectbox("Your level:", [
            "School student",
            "College student",
            "Professional"
        ])

    explain_clicked = st.button("💡 Explain It", key="explain_btn", use_container_width=True)

    if explain_clicked and topic:
        prompt = f"""Explain the topic '{topic}' to a {level}.
Style: {style}

Give a clear engaging explanation.
End with 2-3 follow-up topics they should learn next."""

        with st.spinner("Thinking..."):
            try:
                st.divider()
                st.subheader(f"📖 {topic}")
                st.write(ask(prompt))
            except Exception as e:
                st.error(f"❌ Something went wrong: {e}")

# ── TAB 6 - MIND MAP ──────────────────────────
with tab6:
    st.title("🧠 Mind Map Generator")
    st.write("Type any topic and get a visual concept breakdown!")

    col1, col2 = st.columns(2)
    with col1:
        mm_topic = st.text_input("Enter a topic:", key="mindmap_topic",
                                 placeholder="e.g. Python, World War 2, Calculus...")
    with col2:
        depth = st.selectbox("Detail level:", [
            "Basic (5 main concepts)",
            "Detailed (10 concepts with subtopics)",
        ])

    map_clicked = st.button("🧠 Generate Mind Map", key="mindmap_btn", use_container_width=True)

    if map_clicked and mm_topic:
        prompt = f"""Create a detailed mind map for the topic '{mm_topic}'.
{depth}

Use EXACTLY this text tree format:

🎯 {mm_topic}
│
├── 📌 [Main Concept 1]
│   ├── ▸ [Sub point 1]
│   ├── ▸ [Sub point 2]
│   └── ▸ [Sub point 3]
│
├── 📌 [Main Concept 2]
│   ├── ▸ [Sub point 1]
│   └── ▸ [Sub point 2]
│
└── 📌 [Main Concept 3]
    ├── ▸ [Sub point 1]
    └── ▸ [Sub point 2]

Make it educational and detailed for a student studying '{mm_topic}'."""

        try:
            with st.spinner("Building mind map..."):
                result = ask(prompt)

            st.divider()

            col1, col2 = st.columns([2, 1])

            with col1:
                st.subheader(f"🧠 Mind Map: {mm_topic}")
                for line in result.strip().split("\n"):
                    if "🎯" in line:
                        st.markdown(f"### {line.strip()}")
                    elif "📌" in line:
                        st.markdown(f"**{line.strip()}**")
                    elif "▸" in line:
                        st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;• {line.strip().replace('▸', '').strip()}",
                                    unsafe_allow_html=True)
                    elif line.strip():
                        st.markdown(f"{line.strip()}")

            with col2:
                st.subheader("📚 Learn Next")
                followup_prompt = f"""List 6 related topics to learn after '{mm_topic}'.
Format exactly like this:
1. Topic name — one line reason why
2. Topic name — one line reason why
...and so on"""
                with st.spinner("Finding related topics..."):
                    st.info(ask(followup_prompt))

            st.divider()
            st.subheader("💡 Quick Explanation")
            explain_prompt = f"Give a 3 sentence overview of '{mm_topic}' for a student who just saw this mind map."
            with st.spinner("Generating overview..."):
                st.write(ask(explain_prompt))
        except Exception as e:
            st.error(f"❌ Something went wrong: {e}")