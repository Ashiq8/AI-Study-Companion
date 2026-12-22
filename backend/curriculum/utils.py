import hashlib
import json
import re
from typing import Dict, Any, Optional

def clean_title_for_id(title: str) -> str:
    """Cleans title to produce a simple lowercase string suitable for ID hashing."""
    return re.sub(r'[^a-z0-9]', '', title.lower().strip())

def generate_stable_id(prefix: str, *parts: str) -> str:
    """Generates a deterministic stable ID with a prefix using SHA-256."""
    combined = "_".join(clean_title_for_id(part) for part in parts if part)
    if not combined:
        combined = "default"
    hasher = hashlib.sha256(combined.encode("utf-8"))
    # Use first 12 characters of the hex digest for a clean, readable, unique ID
    return f"{prefix}_{hasher.hexdigest()[:12]}"

def extract_json_from_text(text: str) -> Optional[Any]:
    """
    Extracts valid JSON data from a text block, handling cases where the LLM
    wraps it in markdown block quotes (e.g. ```json ... ```) or appends conversational filler.
    """
    if not text:
        return None
        
    text = text.strip()
    
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
        
    # Pattern to match json code blocks: ```json ... ```
    pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
    match = re.search(pattern, text)
    if match:
        json_content = match.group(1).strip()
        try:
            return json.loads(json_content)
        except json.JSONDecodeError:
            pass
            
    # Try finding the first '{' and last '}'
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_content = text[start_idx:end_idx + 1]
        try:
            return json.loads(json_content)
        except json.JSONDecodeError:
            pass
            
    # Try finding first '[' and last ']' for array responses
    start_idx_arr = text.find("[")
    end_idx_arr = text.rfind("]")
    if start_idx_arr != -1 and end_idx_arr != -1 and end_idx_arr > start_idx_arr:
        json_content = text[start_idx_arr:end_idx_arr + 1]
        try:
            return json.loads(json_content)
        except json.JSONDecodeError:
            pass
            
    return None
