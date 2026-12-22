import fitz
import re
import logging
from typing import List, Dict, Any, Tuple, Optional
from llm.llm_service import LLMService
from curriculum.utils import extract_json_from_text, generate_stable_id

logger = logging.getLogger(__name__)

class CurriculumParser:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def parse_structure(self, pdf_path: str) -> Dict[str, Any]:
        """
        Parses the document structure and returns a dictionary of:
        {
          "book_title": "...",
          "chapters": [
             {
               "title": "...",
               "start_page": 1,
               "end_page": 10,
               "topics": [
                  {
                    "title": "...",
                    "start_page": 1,
                    "end_page": 5,
                    "subtopics": [...]
                  }
               ]
             }
          ]
        }
        Uses a 4-tier hybrid strategy.
        """
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        
        # Determine book title first
        book_title = self._extract_book_title(doc)
        
        # Strategy 1: PDF Outline (Bookmarks)
        logger.info("Attempting Strategy 1: PDF Outline...")
        outline = doc.get_toc()
        if outline and len(outline) >= 2:
            try:
                chapters = self._parse_from_outline(outline, total_pages)
                if chapters:
                    doc.close()
                    return {"book_title": book_title, "chapters": chapters}
            except Exception as e:
                logger.warning(f"Failed parsing outline: {e}. Falling back.")

        # Strategy 2: Table of Contents Pages
        logger.info("Attempting Strategy 2: Table of Contents Page Extraction...")
        toc_pages = self._detect_toc_pages(doc)
        if toc_pages:
            toc_text = ""
            for p_num in toc_pages:
                toc_text += f"\n--- Page {p_num + 1} ---\n" + doc[p_num].get_text()
            
            try:
                chapters = self._parse_toc_text_with_llm(toc_text)
                if chapters:
                    chapters = self._resolve_page_ranges(chapters, total_pages)
                    doc.close()
                    return {"book_title": book_title, "chapters": chapters}
            except Exception as e:
                logger.warning(f"Failed parsing TOC text with LLM: {e}. Falling back.")

        # Strategy 3: Layout Analysis
        logger.info("Attempting Strategy 3: Layout Analysis...")
        try:
            headings = self._scan_layout_for_headings(doc)
            if headings and len(headings) >= 2:
                chapters = self._structure_headings_with_llm(headings)
                if chapters:
                    chapters = self._resolve_page_ranges(chapters, total_pages)
                    doc.close()
                    return {"book_title": book_title, "chapters": chapters}
        except Exception as e:
            logger.warning(f"Failed Strategy 3 Layout Analysis: {e}. Falling back.")

        # Strategy 4: LLM Heading Detection (Window-based)
        logger.info("Attempting Strategy 4: LLM Heading Detection...")
        try:
            chapters = self._detect_headings_via_sliding_window(doc)
            if chapters:
                chapters = self._resolve_page_ranges(chapters, total_pages)
                doc.close()
                return {"book_title": book_title, "chapters": chapters}
        except Exception as e:
            logger.error(f"Failed Strategy 4: {e}")
            
        # Hard Fallback: Treat the entire document as one chapter with one learning object
        logger.warning("All strategies failed. Generating fallback single-chapter curriculum.")
        doc.close()
        return {
            "book_title": book_title,
            "chapters": [
                {
                    "title": "Introduction and Course Overview",
                    "start_page": 1,
                    "end_page": total_pages,
                    "topics": [
                        {
                            "title": "Comprehensive Overview",
                            "start_page": 1,
                            "end_page": total_pages,
                            "subtopics": []
                        }
                    ]
                }
            ]
        }

    def _extract_book_title(self, doc: fitz.Document) -> str:
        """Extracts the title of the book from metadata or first page."""
        meta_title = doc.metadata.get("title")
        if meta_title and len(meta_title.strip()) > 3:
            return meta_title.strip()
            
        # Read the first page and look for the largest text
        first_page = doc[0]
        blocks = first_page.get_text("dict").get("blocks", [])
        largest_text = ""
        largest_size = 0
        
        for b in blocks:
            for line in b.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    size = span.get("size", 0)
                    if size > largest_size and len(text) > 3:
                        largest_size = size
                        largest_text = text
                        
        if largest_text:
            return largest_text
            
        # Fallback to file name
        base = os.path.basename(doc.name)
        name, _ = os.path.splitext(base)
        return name.replace("_", " ").replace("-", " ").title()

    def _parse_from_outline(self, outline: List[List[Any]], total_pages: int) -> List[Dict[str, Any]]:
        """Parses PyMuPDF outline into standard chapters and topics list."""
        chapters = []
        current_chapter = None
        current_topic = None
        
        for level, title, page in outline:
            # PyMuPDF page numbers in get_toc() are 1-based
            page_num = max(1, min(page, total_pages))
            
            if level == 1:
                # Store previous topic
                if current_topic and current_chapter:
                    current_chapter["topics"].append(current_topic)
                    current_topic = None
                # Store previous chapter
                if current_chapter:
                    chapters.append(current_chapter)
                    
                current_chapter = {
                    "title": title,
                    "start_page": page_num,
                    "end_page": total_pages,
                    "topics": []
                }
            elif level == 2:
                if current_chapter:
                    if current_topic:
                        current_chapter["topics"].append(current_topic)
                    current_topic = {
                        "title": title,
                        "start_page": page_num,
                        "end_page": total_pages,
                        "subtopics": []
                    }
            elif level == 3:
                if current_topic:
                    current_topic["subtopics"].append(title)
                    
        # Flush last items
        if current_topic and current_chapter:
            current_chapter["topics"].append(current_topic)
        if current_chapter:
            chapters.append(current_chapter)
            
        # Resolve page ranges
        return self._resolve_page_ranges(chapters, total_pages)

    def _detect_toc_pages(self, doc: fitz.Document) -> List[int]:
        """Detects physical page indices of the Table of Contents."""
        toc_pages = []
        # Typically TOC is in the first 15 pages
        search_limit = min(15, len(doc))
        
        for i in range(search_limit):
            text = doc[i].get_text().lower()
            # Look for indicators
            is_toc = False
            if "table of contents" in text or "contents" in text or "index" in text:
                is_toc = True
            elif re.search(r"\b\d+\s*[\.\-]{3,}\s*\d+\b", text): # dots layout like "Introduction .... 1"
                is_toc = True
                
            # Exclude actual pages that just happen to contain the words in normal paragraphs
            # TOC pages usually have a list of numbers aligned
            if is_toc:
                toc_pages.append(i)
                
        return toc_pages

    def _parse_toc_text_with_llm(self, toc_text: str) -> Optional[List[Dict[str, Any]]]:
        """Sends TOC text to Ollama and asks it to parse the chapters and topics hierarchy."""
        prompt = f"""
You are an expert curriculum extractor. Analyze the following Table of Contents text from a textbook.
Your job is to extract the hierarchical structure of Chapters, Topics, and Subtopics, along with their start page numbers.

Table of Contents Text:
{toc_text}

Instructions:
1. Extract each major Chapter (usually denoted by "Chapter X", "Phase X", "Part X", or roman numerals).
2. Under each Chapter, extract the list of Topics (sections/sub-sections).
3. Under each Topic, extract the list of Subtopics (sub-sections).
4. Extract the physical page number where each chapter and topic starts. If the book page number differs from physical page (e.g. roman numerals), try to map it to the 1-based page index or keep the page number indicated.
5. Return ONLY a valid JSON object matching the following JSON schema. No explanations, no markdown outer text, just the raw JSON.

JSON Schema:
{{
  "chapters": [
    {{
      "title": "Chapter Title",
      "start_page": 1,
      "topics": [
        {{
          "title": "Topic Title",
          "start_page": 1,
          "subtopics": ["Subtopic Title 1", "Subtopic Title 2"]
        }}
      ]
    }}
  ]
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        if parsed and isinstance(parsed, dict) and "chapters" in parsed:
            return parsed["chapters"]
        return None

    def _scan_layout_for_headings(self, doc: fitz.Document) -> List[Dict[str, Any]]:
        """Scans PDF pages, extracting line headings using font size and regex patterns."""
        headings = []
        total_pages = len(doc)
        
        # Regexes for structure
        chapter_regex = re.compile(r"^(Chapter\s+\d+|Phase\s+\d+|Part\s+\d+|[I|V|X|L]+\.\s+[A-Z])", re.IGNORECASE)
        section_regex = re.compile(r"^(\d+\.\d+\s+[A-Z])")
        
        # Determine dominant body font size by sampling
        font_sizes = {}
        for p_idx in range(min(5, total_pages)):
            for block in doc[p_idx].get_text("dict").get("blocks", []):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        size = round(span.get("size", 10), 1)
                        font_sizes[size] = font_sizes.get(size, 0) + len(span.get("text", ""))
                        
        body_size = max(font_sizes, key=font_sizes.get) if font_sizes else 10.0
        
        for p_idx in range(total_pages):
            page = doc[p_idx]
            blocks = page.get_text("dict").get("blocks", [])
            page_num = p_idx + 1
            
            for b in blocks:
                for line in b.get("lines", []):
                    line_text = ""
                    max_size = 0
                    is_bold = False
                    
                    for span in line.get("spans", []):
                        line_text += span.get("text", "")
                        max_size = max(max_size, span.get("size", 0))
                        if "bold" in span.get("font", "").lower() or span.get("flags", 0) & 16:
                            is_bold = True
                            
                    line_text = line_text.strip()
                    if len(line_text) < 4 or len(line_text) > 100:
                        continue
                        
                    # Heuristics for headings:
                    # 1. Matches common heading regexes
                    # 2. Text size is larger than body size, or bold and slightly larger
                    is_heading = False
                    level = 0
                    
                    if chapter_regex.match(line_text):
                        is_heading = True
                        level = 1
                    elif section_regex.match(line_text):
                        is_heading = True
                        level = 2
                    elif max_size > body_size * 1.3:
                        is_heading = True
                        level = 1 if max_size > body_size * 1.6 else 2
                    elif is_bold and max_size > body_size * 1.1:
                        is_heading = True
                        level = 2
                        
                    if is_heading:
                        headings.append({
                            "text": line_text,
                            "page": page_num,
                            "level": level,
                            "font_size": max_size
                        })
                        
        return headings

    def _structure_headings_with_llm(self, headings: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
        """Calls the LLM to structure flat extracted headings list into chapters and topics."""
        # Truncate headings list if it's too long
        headings_str = "\n".join([f"Page {h['page']}: {h['text']} (Level {h['level']})" for h in headings[:150]])
        
        prompt = f"""
You are an expert curriculum builder. Convert the following list of raw page headings extracted from a PDF document into a structured course outline of Chapters, Topics, and Subtopics.

Raw Headings:
{headings_str}

Instructions:
1. Filter out headers/footers, page numbers, or false positives that aren't real course topics.
2. Group the topics under relevant Chapters. If a chapter doesn't have a clear title, group topics into logical chapters.
3. Preserving the exact chronological order of the pages is CRITICAL.
4. For each topic, indicate the exact start page.
5. Return ONLY a valid JSON object matching this schema (do not wrap in anything else except a json block):

JSON Schema:
{{
  "chapters": [
    {{
      "title": "Chapter Title",
      "start_page": 1,
      "topics": [
        {{
          "title": "Topic Title",
          "start_page": 1,
          "subtopics": ["Subtopic 1", "Subtopic 2"]
        }}
      ]
    }}
  ]
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        if parsed and isinstance(parsed, dict) and "chapters" in parsed:
            return parsed["chapters"]
        return None

    def _detect_headings_via_sliding_window(self, doc: fitz.Document) -> Optional[List[Dict[str, Any]]]:
        """Page-by-page heading analysis (Strategy 4) using sliding windows of page headers."""
        # Extract first 3 lines of each page to identify heading transitions
        page_headers = []
        for p_idx in range(len(doc)):
            page_text = doc[p_idx].get_text()
            lines = [line.strip() for line in page_text.split("\n") if line.strip()]
            header_snippet = " | ".join(lines[:3])
            page_headers.append(f"Page {p_idx+1}: {header_snippet}")
            
        headers_summary = "\n".join(page_headers)
        prompt = f"""
Analyze the headers and snippets of the textbook pages below. Identify where new Chapters and Topics start.
Return a structured curriculum outline in JSON.

Page Headers:
{headers_summary}

JSON Schema to return:
{{
  "chapters": [
    {{
      "title": "Chapter Title",
      "start_page": 1,
      "topics": [
        {{
          "title": "Topic Title",
          "start_page": 1,
          "subtopics": []
        }}
      ]
    }}
  ]
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        if parsed and isinstance(parsed, dict) and "chapters" in parsed:
            return parsed["chapters"]
        return None

    def _resolve_page_ranges(self, chapters: List[Dict[str, Any]], total_pages: int) -> List[Dict[str, Any]]:
        """Computes end page numbers for all chapters and topics to establish continuous ranges."""
        if not chapters:
            return []
            
        # Flatten all chapters and topics to calculate ranges chronologically
        flattened_items = []
        for ch_idx, ch in enumerate(chapters):
            flattened_items.append({
                "type": "chapter",
                "index": ch_idx,
                "start_page": ch.get("start_page", 1)
            })
            for t_idx, topic in enumerate(ch.get("topics", [])):
                flattened_items.append({
                    "type": "topic",
                    "chapter_index": ch_idx,
                    "topic_index": t_idx,
                    "start_page": topic.get("start_page", 1)
                })
                
        # Sort items by start page
        flattened_items.sort(key=lambda x: x["start_page"])
        
        # Resolve end pages
        for i in range(len(flattened_items)):
            current = flattened_items[i]
            # Next start page is either the next item's start page, or total pages + 1
            next_start = total_pages + 1
            if i + 1 < len(flattened_items):
                next_start = flattened_items[i+1]["start_page"]
                
            end_page = max(current["start_page"], next_start - 1)
            end_page = min(end_page, total_pages)
            
            if current["type"] == "chapter":
                chapters[current["index"]]["end_page"] = end_page
            else:
                chapters[current["chapter_index"]]["topics"][current["topic_index"]]["end_page"] = end_page
                
        # Re-verify and ensure chapter end_page envelopes all topic end_pages
        for ch in chapters:
            if ch.get("topics"):
                ch["start_page"] = min(t["start_page"] for t in ch["topics"])
                ch["end_page"] = max(t["end_page"] for t in ch["topics"])
            else:
                ch["end_page"] = min(ch.get("end_page", ch["start_page"]), total_pages)
                
        return chapters
