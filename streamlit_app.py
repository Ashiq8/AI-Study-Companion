"""
Streamlit Frontend Application for Adaptive AI Learning System.
Provides a modern, interactive, step-by-step UI for PDF upload, quiz assessments, adaptive study notes, and improvement tracking.
"""

import os
import requests
import streamlit as st

# Configure Streamlit page layout and theme
st.set_page_config(
    page_title="AI Adaptive Learning System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Backend API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

# Custom CSS for modern dark-themed aesthetics and card styling
CUSTOM_CSS = """
<style>
    /* Global Page Styling */
    .stApp {
        background-color: #0e1117;
        color: #e0e6ed;
        font-family: 'Inter', sans-serif;
    }
    
    /* Header Gradient */
    .main-header {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #ec4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 2.5rem;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #94a3b8;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Card Containers */
    .custom-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    }
    
    /* Badges */
    .topic-badge {
        display: inline-block;
        background: #3b82f6;
        color: #ffffff;
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 8px;
        margin-bottom: 8px;
    }
    .weak-badge {
        background: #f59e0b;
        color: #000000;
    }
    .strong-badge {
        background: #10b981;
        color: #ffffff;
    }
    .score-badge {
        background: linear-gradient(135deg, #3b82f6, #8b5cf6);
        color: #ffffff;
        padding: 12px 24px;
        border-radius: 12px;
        font-size: 1.5rem;
        font-weight: 700;
        text-align: center;
    }
    
    /* Custom Button Styling */
    .stButton>button {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.5rem;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.4);
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# Initialize Session State Variables
if "step" not in st.session_state:
    st.session_state.step = "upload"  # Steps: upload -> first_quiz -> first_eval -> notes -> second_quiz -> final_report
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "topics" not in st.session_state:
    st.session_state.topics = []
if "first_questions" not in st.session_state:
    st.session_state.first_questions = []
if "first_answers" not in st.session_state:
    st.session_state.first_answers = {}
if "first_eval" not in st.session_state:
    st.session_state.first_eval = None
if "weak_topics" not in st.session_state:
    st.session_state.weak_topics = []
if "personalized_notes" not in st.session_state:
    st.session_state.personalized_notes = {}
if "second_questions" not in st.session_state:
    st.session_state.second_questions = []
if "second_answers" not in st.session_state:
    st.session_state.second_answers = {}
if "improvement_report" not in st.session_state:
    st.session_state.improvement_report = None


# Helper function to test API health
def check_api_health():
    try:
        res = requests.get(f"{API_BASE_URL}/", timeout=3)
        return res.status_code == 200
    except Exception:
        return False


# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/isometric-folders/100/brain.png", width=64)
    st.title("Navigation & History")
    
    api_online = check_api_health()
    if api_online:
        st.success("🟢 Backend API: Connected")
    else:
        st.error(f"🔴 Backend Offline ({API_BASE_URL})")
        st.info("Run `python app.py` to start the backend.")

    st.markdown("---")
    
    if st.button("🔄 Reset / New PDF Upload"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

    st.markdown("### 📜 Past Sessions History")
    if api_online:
        try:
            hist_res = requests.get(f"{API_BASE_URL}/api/progress/history", timeout=5)
            if hist_res.status_code == 200:
                history_data = hist_res.json().get("history", [])
                if history_data:
                    for item in reversed(history_data[-5:]):
                        st.markdown(
                            f"**📄 {item.get('filename', 'Doc')}**  \n"
                            f"Topics: {item.get('topics_count', 0)} | Weak: {item.get('weak_topics_count', 0)}  \n"
                            f"Score: {item.get('first_percentage', 0)}%  "
                            f"{'-> Improvement: +' + str(item.get('improvement_percentage')) + '%' if item.get('improvement_percentage') is not None else ''}"
                        )
                        st.markdown("---")
                else:
                    st.caption("No saved learning sessions found.")
        except Exception as e:
            st.caption("Unable to load history.")

# Main Application Title
st.markdown("<h1 class='main-header'>Adaptive AI Learning System</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-header'>Powered by RAG (FAISS + SentenceTransformers) and local Ollama Llama 3</p>", unsafe_allow_html=True)


# STEP 1: UPLOAD PDF
if st.session_state.step == "upload":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("📁 Step 1: Upload Your Learning PDF Document")
    st.write("Upload any textbook, lecture slide, or research paper PDF. The system will extract topics, build vector embeddings, and generate a baseline diagnostic test.")
    
    uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])
    
    if uploaded_file is not None:
        if st.button("🚀 Process Document & Build Knowledge Graph"):
            with st.spinner("Reading PDF, generating FAISS vector embeddings & extracting major topics via local Ollama Llama 3..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                    response = requests.post(f"{API_BASE_URL}/api/upload", files=files, timeout=120)
                    
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.session_id = data["session_id"]
                        st.session_state.topics = data.get("topics", [])
                        st.session_state.first_questions = data.get("first_assessment_questions", [])
                        st.session_state.step = "first_quiz"
                        st.success(f"Processed {data.get('total_pages')} pages and extracted {len(st.session_state.topics)} topics!")
                        st.rerun()
                    else:
                        st.error(f"Error processing PDF: {response.json().get('detail', 'Unknown error')}")
                except Exception as e:
                    st.error(f"Failed to connect to backend server: {str(e)}")
    st.markdown("</div>", unsafe_allow_html=True)


# STEP 2: FIRST QUIZ ASSESSMENT
elif st.session_state.step == "first_quiz":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("🎯 Step 2: Diagnostic Baseline Assessment")
    st.write(f"The AI has extracted **{len(st.session_state.topics)} major topics** from your document and generated 1 target MCQ for each topic. Answer all questions below:")
    
    # Display extracted topics list
    st.write("**Extracted Major Topics:**")
    topic_html = "".join([f"<span class='topic-badge'>{t}</span>" for t in st.session_state.topics])
    st.markdown(topic_html, unsafe_allow_html=True)
    st.markdown("---")
    
    # Render Quiz Form
    with st.form("first_quiz_form"):
        user_answers = {}
        for index, q in enumerate(st.session_state.first_questions):
            q_id = q["question_id"]
            st.markdown(f"#### Q{index+1}. {q['question']}")
            st.caption(f"📌 Topic: **{q['topic']}** | Difficulty: {q.get('difficulty_level', 'Medium')}")
            
            options = q.get("options", {})
            choice = st.radio(
                f"Select answer for Q{index+1}:",
                options=list(options.keys()),
                format_func=lambda k: f"{k}) {options[k]}",
                key=f"radio_{q_id}"
            )
            user_answers[q_id] = choice
            st.markdown("---")
            
        submitted = st.form_submit_button("📩 Submit Assessment & Evaluate")
        if submitted:
            with st.spinner("Evaluating responses, isolating weak topics, and retrieving adaptive study notes..."):
                try:
                    payload = {
                        "session_id": st.session_state.session_id,
                        "answers": user_answers
                    }
                    res = requests.post(f"{API_BASE_URL}/api/assessment/submit-first", json=payload, timeout=120)
                    if res.status_code == 200:
                        res_data = res.json()
                        st.session_state.first_eval = res_data.get("evaluation", {})
                        st.session_state.weak_topics = res_data.get("weak_topics", [])
                        st.session_state.personalized_notes = res_data.get("personalized_notes", {})
                        st.session_state.second_questions = res_data.get("second_assessment_questions", [])
                        st.session_state.step = "first_eval"
                        st.rerun()
                    else:
                        st.error(f"Error submitting answers: {res.json().get('detail')}")
                except Exception as e:
                    st.error(f"API request error: {str(e)}")
    st.markdown("</div>", unsafe_allow_html=True)


# STEP 3: FIRST EVALUATION & WEAK TOPIC DIAGNOSTICS
elif st.session_state.step == "first_eval":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("📊 Step 3: Diagnostic Assessment Evaluation")
    
    eval_data = st.session_state.first_eval
    percentage = eval_data.get("percentage", 0.0)
    score_str = eval_data.get("overall_score", "0/0")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(f"<div class='score-badge'>Score: {score_str}<br><span style='font-size:1rem;'>({percentage}%)</span></div>", unsafe_allow_html=True)
    with col2:
        st.info(f"**Feedback:** {eval_data.get('feedback', '')}")

    st.markdown("---")
    col_a, col_b = st.columns(2)
    
    with col_a:
        st.markdown("### 🟢 Strong Topics (Mastered)")
        strong_topics = eval_data.get("strong_topics", [])
        if strong_topics:
            for st_topic in strong_topics:
                st.markdown(f"<span class='topic-badge strong-badge'>✓ {st_topic}</span>", unsafe_allow_html=True)
        else:
            st.caption("No strong topics identified in this assessment.")

    with col_b:
        st.markdown("### ⚠️ Weak Topics (Needs Remediation)")
        weak_topics = eval_data.get("weak_topics", [])
        if weak_topics:
            for w_topic in weak_topics:
                st.markdown(f"<span class='topic-badge weak-badge'>⚠ {w_topic}</span>", unsafe_allow_html=True)
        else:
            st.success("🎉 Perfect Score! No weak topics detected.")

    st.markdown("<br>", unsafe_allow_html=True)
    if weak_topics:
        if st.button("📚 Proceed to Personalized Study Notes"):
            st.session_state.step = "notes"
            st.rerun()
    else:
        st.balloons()
        st.success("Congratulations! You mastered all topics. You can upload a new PDF anytime.")
    st.markdown("</div>", unsafe_allow_html=True)


# STEP 4: PERSONALIZED STUDY NOTES FOR WEAK TOPICS
elif st.session_state.step == "notes":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("📖 Step 4: AI Adaptive Study Notes")
    st.write("Below are simple, restructured study notes synthesized specifically for your weak topics using RAG retrieval from your document.")
    
    notes = st.session_state.personalized_notes
    weak_topics = st.session_state.weak_topics
    
    if weak_topics and notes:
        tabs = st.tabs(weak_topics)
        for i, topic in enumerate(weak_topics):
            with tabs[i]:
                topic_note = notes.get(topic, {})
                st.markdown(f"### 💡 Concept: {topic}")
                st.markdown(f"**Simplified Explanation:**  \n{topic_note.get('explanation', '')}")
                st.markdown(f"**🌍 Real-Life Example:**  \n{topic_note.get('real_life_example', '')}")
                
                st.markdown("**📌 Key Points to Remember:**")
                for pt in topic_note.get("important_points", []):
                    st.markdown(f"- {pt}")
                
                st.markdown("**⚠️ Common Mistakes to Avoid:**")
                for err in topic_note.get("common_mistakes", []):
                    st.markdown(f"- {err}")
                
                st.info(f"**Summary:** {topic_note.get('summary', '')}")
                
        st.markdown("---")
        if st.button("📝 Take 2nd Targeted Assessment for Weak Topics"):
            st.session_state.step = "second_quiz"
            st.rerun()
    else:
        st.info("No study notes required.")
        if st.button("Return to Evaluation"):
            st.session_state.step = "first_eval"
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# STEP 5: SECOND TARGETED QUIZ ASSESSMENT
elif st.session_state.step == "second_quiz":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("📝 Step 5: Second Targeted Assessment")
    st.write("This second assessment contains NEW questions generated exclusively for your weak topics to verify your understanding of the study notes.")
    
    with st.form("second_quiz_form"):
        user_second_answers = {}
        for index, q in enumerate(st.session_state.second_questions):
            q_id = q["question_id"]
            st.markdown(f"#### Q{index+1}. {q['question']}")
            st.caption(f"📌 Targeted Weak Topic: **{q['topic']}** | Difficulty: {q.get('difficulty_level', 'Easy-Medium')}")
            
            options = q.get("options", {})
            choice = st.radio(
                f"Select answer for Q{index+1}:",
                options=list(options.keys()),
                format_func=lambda k: f"{k}) {options[k]}",
                key=f"radio_sec_{q_id}"
            )
            user_second_answers[q_id] = choice
            st.markdown("---")
            
        submitted_sec = st.form_submit_button("🏆 Submit 2nd Assessment & View Final Report")
        if submitted_sec:
            with st.spinner("Evaluating 2nd assessment & compiling improvement analytics..."):
                try:
                    payload = {
                        "session_id": st.session_state.session_id,
                        "answers": user_second_answers
                    }
                    res = requests.post(f"{API_BASE_URL}/api/assessment/submit-second", json=payload, timeout=60)
                    if res.status_code == 200:
                        res_data = res.json()
                        st.session_state.improvement_report = res_data.get("improvement_report", {})
                        st.session_state.step = "final_report"
                        st.rerun()
                    else:
                        st.error(f"Error evaluating 2nd assessment: {res.json().get('detail')}")
                except Exception as e:
                    st.error(f"API connection error: {str(e)}")
    st.markdown("</div>", unsafe_allow_html=True)


# STEP 6: FINAL IMPROVEMENT REPORT & PROGRESS SAVED
elif st.session_state.step == "final_report":
    st.markdown("<div class='custom-card'>", unsafe_allow_html=True)
    st.subheader("🏆 Step 6: Final Learning Improvement Report")
    
    report = st.session_state.improvement_report or {}
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("1st Assessment Score", report.get("first_score", "N/A"))
    with col2:
        st.metric("2nd Assessment Score", report.get("second_score", "N/A"))
    with col3:
        imp = report.get("improvement_percentage", 0.0)
        st.metric("Net Score Improvement", f"+{imp}%", delta=f"{imp}%")

    st.markdown("---")
    st.success(f"**Recommendations:** {report.get('recommendations', '')}")
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("### 🎉 Topics Successfully Improved")
        improved = report.get("improved_topics", [])
        if improved:
            for t in improved:
                st.markdown(f"<span class='topic-badge strong-badge'>✓ {t}</span>", unsafe_allow_html=True)
        else:
            st.caption("No topics recorded as improved.")

    with col_b:
        st.markdown("### 🔍 Still Weak Topics")
        still_weak = report.get("still_weak_topics", [])
        if still_weak:
            for t in still_weak:
                st.markdown(f"<span class='topic-badge weak-badge'>⚠ {t}</span>", unsafe_allow_html=True)
        else:
            st.success("Zero weak topics remain! Full mastery achieved.")

    st.markdown("---")
    st.info("💾 Progress saved automatically to `database/progress.json`!")
    
    if st.button("🚀 Start New Learning Session"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
