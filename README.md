# 📚 StudyMate AI — Agentic Study Planner

An AI study assistant that turns your PDFs into a personalised study plan, quizzes you, and re-plans around the topics you get wrong.

**🔗 Live demo:** https://studymate-ai-mxc3dijgtuvqg67mar89ju.streamlit.app/

## v1 → v2

| | v1 | v2 (this version) |
|---|---|---|
| Approach | Separate manual tools in tabs | A multi-step LangGraph agent that decides what to do next |
| PDF Q&A | First 4,000 characters sent to the LLM | Chunking + TF-IDF similarity retrieval, with source excerpts shown |
| Reliability | Single API call, no retries | Retries with backoff, JSON validation, loop cap, error handling |

The original tools (YouTube summarizer, notes, flashcards, quiz, topic explainer, mind map) are still available as manual mode.

## How the agent works

```mermaid
flowchart TD
    A[Upload PDFs + goal + days] --> B[Extract topics]
    B --> C[Build day-by-day plan]
    C --> D[Find web resources]
    D --> E[Generate quiz from retrieved chunks]
    E --> F[User answers quiz]
    F --> G[Grade by topic]
    G --> H[Re-plan: add revision for weak topics]
    H --> I{Weak topics left and rounds < 3?}
    I -- Yes --> D
    I -- No --> J[Done]
```

- **State:** the agent keeps topics, schedule, resources, quiz, per-topic scores, weak topics and a round counter.
- **Two entry paths:** a fresh run starts at topic extraction. Once the user submits quiz answers, the graph starts at grading instead.
- **Decision point:** after each re-plan, a conditional edge loops back if weak topics remain and fewer than 3 rounds have run, otherwise it finishes.
- **Retrieval:** quiz questions are generated only from the chunks most relevant to each topic, and previously asked questions are excluded to avoid repeats.

## Features

- **🤖 Study Agent:** topic extraction, day-wise schedule, web resources, adaptive quizzes, grade-and-replan loop
- **📄 PDF Chat:** retrieval-based answers with the source excerpts used
- **🎥 YouTube Summarizer**, **🗒️ Notes & Flashcards**, **❓ Quiz**, **💡 Topic Explainer**, **🧠 Mind Map**

## Tech stack

Python · LangGraph · Scikit-learn (TF-IDF retrieval) · Streamlit · OpenRouter API (OpenAI SDK) · PyPDF2 · ddgs (web search) · youtube-transcript-api

## Results

- Tested on [N] PDFs
- Topics extracted per PDF: [X–Y]
- Planning pass (upload to first quiz): ~[Z] seconds
- Quiz score after re-planning: [A]% → [B]% on weak topics

## Limitations and next steps

- **Scanned or image-only PDFs are not supported.** PyPDF2 reads text only, so OCR is a planned improvement.
- **Retrieval is keyword-based (TF-IDF).** Embeddings with a vector store such as FAISS would match meaning rather than keywords.
- **Quiz questions are not verified.** A second LLM pass could check each question and its answer against the source chunk.
- **Round 1 quizzes the first four topics only.** Rotating topics by schedule day would give full coverage.

## Run locally

```bash
git clone https://github.com/mahekmulchandani88-hub/Studymate-AI.git
cd Studymate-AI
pip install -r requirements.txt
```

Create a `.env` file in the project folder containing:

```
OPENROUTER_API_KEY=your_key_here
```

Then start the app:

```bash
streamlit run app.py
```

## Project structure

```
app.py            Streamlit UI (agent tab + manual tools)
agent/
  state.py        Agent state definition
  tools.py        LLM calls, PDF loading, chunking, TF-IDF retrieval, web search
  graph.py        LangGraph nodes, routing and loop logic
```

## Screenshots

![Agent log and schedule](screenshots/agent-schedule.png)
![Adaptive quiz](screenshots/quiz.png)
![Scores after re-planning](screenshots/scores.png)
![PDF Chat with source excerpts](screenshots/pdf-chat.png)

---

*Built with ❤️ using Python and Streamlit*
