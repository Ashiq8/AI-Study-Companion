"""
Script to generate a highly detailed, professional PDF specification document for the
Adaptive AI Learning System using RAG and Groq.
Uses ReportLab to build a styled PDF document with tables, headers, footers, callouts, and flow steps.
"""

import sys
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

# Output PDF File Name
OUTPUT_PDF_PATH = Path("Adaptive_AI_Learning_System_Specification.pdf")


class NumberedCanvas(canvas.Canvas):
    """Custom canvas that adds page numbers and running header/footer dynamically."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            super().showPage()
        super().save()

    def draw_header_footer(self, page_count):
        self.saveState()
        
        # Header (Skip on Page 1)
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#6366f1"))
            self.drawString(54, 11 * inch - 36, "ADAPTIVE AI LEARNING SYSTEM USING RAG & GROQ")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748b"))
            self.drawRightString(8.5 * inch - 54, 11 * inch - 36, "TECHNICAL SPECIFICATION & WORKFLOW")
            
            self.setStrokeColor(colors.HexColor("#e2e8f0"))
            self.setLineWidth(0.75)
            self.line(54, 11 * inch - 42, 8.5 * inch - 54, 11 * inch - 42)

        # Footer (On all pages)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(54, 36, "Confidential & Proprietary — AI Adaptive Learning Architecture")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(8.5 * inch - 54, 36, page_text)
        
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.75)
        self.line(54, 46, 8.5 * inch - 54, 46)

        self.restoreState()


def build_pdf():
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF_PATH),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom Color Palette
    PRIMARY = colors.HexColor("#4f46e5")    # Indigo
    SECONDARY = colors.HexColor("#7c3aed")  # Purple
    ACCENT = colors.HexColor("#0284c7")     # Ocean Blue
    TEXT_DARK = colors.HexColor("#1e293b")  # Dark Slate
    TEXT_MUTED = colors.HexColor("#64748b") # Muted Gray
    BG_LIGHT = colors.HexColor("#f8fafc")   # Light Slate Background
    BORDER_COLOR = colors.HexColor("#cbd5e1")

    # Custom Paragraph Styles
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=PRIMARY,
        alignment=0,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=12,
        leading=16,
        textColor=TEXT_MUTED,
        spaceAfter=15
    )

    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=PRIMARY,
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=SECONDARY,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_DARK,
        spaceAfter=6
    )

    bullet_style = ParagraphStyle(
        "BulletCustom",
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    code_style = ParagraphStyle(
        "CodeBlock",
        parent=body_style,
        fontName="Courier",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0f172a"),
        backColor=colors.HexColor("#f1f5f9"),
        borderColor=colors.HexColor("#cbd5e1"),
        borderWidth=0.5,
        borderPadding=6,
        spaceAfter=8
    )

    callout_style = ParagraphStyle(
        "CalloutText",
        parent=body_style,
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155")
    )

    elements = []

    # Title Block
    elements.append(Paragraph("Adaptive AI Learning System using RAG & Groq", title_style))
    elements.append(Paragraph("Detailed Architecture, Technical Workflow & System Specification", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceBefore=0, spaceAfter=15))

    # Meta Info Table
    meta_data = [
        [
            Paragraph("<b>Version:</b> 1.0.0", body_style),
            Paragraph("<b>LLM Model:</b> Groq llama-3.3-70b-versatile", body_style),
        ],
        [
            Paragraph("<b>Tech Stack:</b> FastAPI, Streamlit, PyMuPDF, FAISS", body_style),
            Paragraph("<b>Embedding Model:</b> sentence-transformers (all-MiniLM-L6-v2)", body_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[3.25 * inch, 3.25 * inch])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 15))

    # Section 1: Executive Summary & System Objectives
    elements.append(Paragraph("1. Executive Summary & Core Objectives", h1_style))
    elements.append(Paragraph(
        "Traditional educational materials offer a standardized, static learning experience that fails to address "
        "individual student knowledge gaps. The <b>Adaptive AI Learning System</b> transforms static PDF documents into an "
        "interactive, personalized, self-correcting learning environment using Retrieval-Augmented Generation (RAG) and ultra-fast "
        "LLM inference via Groq.",
        body_style
    ))
    
    elements.append(Paragraph("<b>Primary Functional Objectives:</b>", h2_style))
    elements.append(Paragraph("• <b>Document Processing & Vectorization:</b> Ingest PDF files, extract cleaned text, chunk text semantically, and index in a FAISS vector database.", bullet_style))
    elements.append(Paragraph("• <b>Intelligent Topic Extraction:</b> Automatically extract core educational concepts while filtering out meta-data (TOC, headers, footers, references).", bullet_style))
    elements.append(Paragraph("• <b>Targeted Diagnostic Assessment:</b> Generate exactly ONE multiple-choice question per extracted topic for baseline evaluation.", bullet_style))
    elements.append(Paragraph("• <b>Weak Topic Identification & RAG Remediation:</b> Isolate topics where the student showed misconceptions, retrieve relevant document chunks from FAISS, and generate simplified study notes.", bullet_style))
    elements.append(Paragraph("• <b>Second Adaptive Assessment & Improvement Tracking:</b> Re-evaluate student performance on weak topics with new targeted questions and compute net percentage improvement.", bullet_style))

    elements.append(Spacer(1, 10))

    # Section 2: Complete Operational Workflow Diagram & Step Breakdown
    elements.append(Paragraph("2. End-to-End Operational Workflow", h1_style))
    elements.append(Paragraph(
        "The system executes a strict 17-step sequential workflow divided into three distinct operational phases: "
        "<b>Phase A (Ingestion & Indexing)</b>, <b>Phase B (Diagnostic Evaluation & Remediation)</b>, and <b>Phase C (Adaptive Re-assessment & Persistence)</b>.",
        body_style
    ))

    # Workflow Steps Table
    flow_table_data = [
        [Paragraph("<b>Step</b>", body_style), Paragraph("<b>Stage / Action</b>", body_style), Paragraph("<b>Component / Engine</b>", body_style), Paragraph("<b>Output Artifact</b>", body_style)],
        ["1", "PDF Upload", "FastAPI / UploadFile", "Raw PDF File"],
        ["2", "Text Extraction", "PyMuPDF (fitz)", "Cleaned Full Document Text"],
        ["3", "Text Chunking", "LangChain RecursiveSplitter", "800-char Overlapping Chunks"],
        ["4", "Embedding Generation", "SentenceTransformers (all-MiniLM)", "384-dim Dense Vector Arrays"],
        ["5", "Vector Database Indexing", "FAISS IndexFlatIP", "Persisted .faiss & metadata.json"],
        ["6", "Topic Extraction", "Groq (llama-3.3-70b-versatile)", "JSON List of Major Topics"],
        ["7", "1st Quiz Generation", "Groq Question Generator", "1 MCQ per Topic"],
        ["8", "1st Assessment Test", "Streamlit Quiz Interface", "Student Response Map"],
        ["9", "Diagnostic Evaluation", "Evaluator Service", "Score, Strong & Weak Topics"],
        ["10", "Semantic Chunk Retrieval", "FAISS Retriever Engine", "Top-k Context Chunks"],
        ["11", "Personalized Notes Synthesis", "Groq Rewriter Module", "Simplified Study Notes"],
        ["12", "Study Phase", "Streamlit Adaptive Study Cards", "Student Comprehension"],
        ["13", "2nd Quiz Generation", "Groq Targeted Quiz Module", "1 New MCQ per Weak Topic"],
        ["14", "2nd Assessment Test", "Streamlit Targeted Quiz Form", "2nd Response Map"],
        ["15", "Re-assessment Evaluation", "Evaluator Service", "2nd Score & Improved Topics"],
        ["16", "Improvement Analytics", "Analytics Engine", "Net % Improvement Report"],
        ["17", "Progress Persistence", "Progress DB (JSON)", "Persisted database/progress.json"]
    ]

    flow_table = Table(flow_table_data, colWidths=[0.4 * inch, 1.8 * inch, 2.2 * inch, 2.1 * inch])
    flow_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('LEADING', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(flow_table)

    elements.append(Spacer(1, 15))

    # Section 3: Detailed Technical Architecture & Module Specifications
    elements.append(Paragraph("3. Technical Architecture & Module Specifications", h1_style))

    elements.append(Paragraph("3.1 RAG Subsystem (`services/rag/`)", h2_style))
    elements.append(Paragraph(
        "• <b>PDF Reader (`pdf_reader.py`):</b> Uses PyMuPDF (`fitz`) to extract text page-by-page. Automatically strips non-printable control characters and normalizes whitespace.<br/>"
        "• <b>Chunker (`chunker.py`):</b> Uses LangChain's `RecursiveCharacterTextSplitter` with <code>chunk_size=800</code> and <code>chunk_overlap=150</code>. Separators prioritize double newlines, single newlines, and sentence boundary periods.<br/>"
        "• <b>Embedder (`embedding.py`):</b> Employs a singleton instance of <code>sentence-transformers/all-MiniLM-L6-v2</code> producing 384-dimensional normalized vector embeddings.<br/>"
        "• <b>Vector Store (`vector_store.py`):</b> Manages disk-persisted FAISS <code>IndexFlatIP</code> indices stored in <code>vector_db/{session_id}/index.faiss</code> alongside <code>metadata.json</code>.<br/>"
        "• <b>Retriever (`retriever.py`):</b> High-level semantic search fetcher retrieving top-k (3 to 4) relevant chunks per topic query.",
        body_style
    ))

    elements.append(Paragraph("3.2 Groq AI & LLM Engine (`services/ai/`)", h2_style))
    elements.append(Paragraph(
        "• <b>LLM Client Utility (`llm_utils.py`):</b> Wraps the official Groq SDK calling <code>llama-3.3-70b-versatile</code> with <code>response_format={'type': 'json_object'}</code>. Strips markdown fences and enforces strict JSON validation.<br/>"
        "• <b>Topic Extractor (`topic_extractor.py`):</b> Prompts Groq to extract 3 to 10 major conceptual topics while ignoring headers, footers, table of contents, index pages, page numbers, and author credits.<br/>"
        "• <b>Question Generator (`question_generator.py`):</b> Generates <b>exactly 1 MCQ per topic</b> for the 1st quiz. For the 2nd assessment, generates new targeted MCQs based on personalized study notes.<br/>"
        "• <b>Evaluator (`evaluator.py`):</b> Compares student choices with ground-truth correct options. Computes initial score, percentage, isolates strong vs. weak topics, and evaluates post-remediation net score improvement.<br/>"
        "• <b>Rewriter (`rewriter.py`):</b> Synthesizes structured study notes for weak topics featuring 5 mandatory sections: <i>Explanation</i>, <i>Real-life Example</i>, <i>Important Points</i>, <i>Common Mistakes</i>, and <i>Summary</i>.",
        body_style
    ))

    elements.append(Spacer(1, 10))

    # Section 4: Data Schema & API Endpoints
    elements.append(Paragraph("4. Data Schema & REST API Specifications", h1_style))
    elements.append(Paragraph("The system maintains persistence using <code>database/progress.json</code>. Below is the JSON schema specification for each session record:", body_style))

    json_schema_sample = """{
  "session_id": "uuid-string",
  "filename": "document.pdf",
  "upload_time": "2026-07-24T14:00:00Z",
  "extracted_topics": ["Topic A", "Topic B", "Topic C"],
  "first_assessment": {
    "questions": [ {"question_id": "q1_1", "topic": "Topic A", "options": {...}, "correct_answer": "A"} ],
    "user_answers": {"q1_1": "A"},
    "evaluation": {"overall_score": "2/3", "percentage": 66.67, "weak_topics": ["Topic B"]}
  },
  "weak_topics": ["Topic B"],
  "personalized_notes": { "Topic B": {"explanation": "...", "real_life_example": "...", "important_points": [...]} },
  "second_assessment": {
    "questions": [ {"question_id": "q2_1", "topic": "Topic B", "options": {...}, "correct_answer": "C"} ],
    "evaluation": {"improvement_percentage": 16.67, "improved_topics": ["Topic B"]}
  },
  "final_score": "3/4 (75.0%)",
  "improvement_percentage": 16.67
}"""
    elements.append(Paragraph(json_schema_sample.replace("\n", "<br/>").replace(" ", "&nbsp;"), code_style))

    elements.append(Paragraph("<b>FastAPI REST Router Summary:</b>", h2_style))
    
    api_table_data = [
        [Paragraph("<b>HTTP Method</b>", body_style), Paragraph("<b>Endpoint Route</b>", body_style), Paragraph("<b>Description / Action</b>", body_style)],
        ["POST", "/api/upload", "Uploads PDF, chunks text, builds FAISS index, extracts topics, pre-generates 1st quiz."],
        ["GET", "/api/assessment/first/{session_id}", "Fetches pre-generated 1st assessment questions for a session."],
        ["POST", "/api/assessment/submit-first", "Evaluates 1st quiz, isolates weak topics, generates notes & 2nd quiz."],
        ["GET", "/api/tutor/notes/{session_id}", "Retrieves personalized study notes for weak topics."],
        ["GET", "/api/assessment/second/{session_id}", "Fetches 2nd assessment questions generated for weak topics."],
        ["POST", "/api/assessment/submit-second", "Evaluates 2nd quiz, computes net improvement %, saves progress."],
        ["GET", "/api/progress/history", "Returns list of all past learning session summaries."]
    ]
    api_table = Table(api_table_data, colWidths=[1.1 * inch, 2.4 * inch, 3.0 * inch])
    api_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), SECONDARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('LEADING', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(api_table)

    elements.append(Spacer(1, 15))

    # Section 5: Key Equations & Metrics
    elements.append(Paragraph("5. Evaluation Formulae & Analytical Metrics", h1_style))
    elements.append(Paragraph(
        "<b>1st Assessment Score Percentage:</b><br/>"
        "$$\\text{Initial Percentage} = \\left( \\frac{\\text{Correct Answers (1st Quiz)}}{\\text{Total Extracted Topics}} \\right) \\times 100$$<br/><br/>"
        "<b>Overall Post-Remediation Score Percentage:</b><br/>"
        "$$\\text{Final Combined Percentage} = \\left( \\frac{\\text{Correct (1st Quiz)} + \\text{Correct (2nd Quiz)}}{\\text{Total Questions (1st Quiz)} + \\text{Weak Topics Count}} \\right) \\times 100$$<br/><br/>"
        "<b>Net Score Improvement Percentage:</b><br/>"
        "$$\\text{Improvement \\%} = \\text{Final Combined Percentage} - \\text{Initial Percentage}$$",
        body_style
    ))

    # Build Document
    doc.build(elements, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF specification document: {OUTPUT_PDF_PATH.resolve()}")


if __name__ == "__main__":
    build_pdf()
