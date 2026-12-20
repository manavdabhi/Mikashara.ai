# backend/chunking.py
import re
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.config import CHUNK_SIZE, CHUNK_OVERLAP

# Regex patterns matching common legal structures:
# Section 12, Sec. 12, § 12, Article 5, Clause 3, 1., (a), (i), etc.
CLAUSE_PATTERN = re.compile(
    r'(?m)^(?:\s*(?:Section|Sec\.|Article|Art\.|Clause|Order|Rule)\s+\d+[\w\.\-]*|\s*§\s*\d+|\s*\d+\.\s+[A-Z]|\s*\([a-z0-9]+\)\s+)',
    re.IGNORECASE
)

def clause_aware_chunking(pages_text: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Takes a list of page dicts: [{'page_number': 1, 'text': '...'}]
    Returns a list of chunk dicts: [{'page_number': int, 'chunk_text': str}]
    
    Applies legal clause / section boundary detection with fallback to RecursiveCharacterTextSplitter.
    """
    fallback_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunks: List[Dict[str, Any]] = []

    for page_info in pages_text:
        page_num = page_info["page_number"]
        text = page_info["text"].strip()
        if not text:
            continue

        # Look for clause split markers
        matches = list(CLAUSE_PATTERN.finditer(text))
        
        if len(matches) >= 2:
            # Document has recognizable legal structure markers
            split_indices = [m.start() for m in matches] + [len(text)]
            for i in range(len(split_indices) - 1):
                section_text = text[split_indices[i]:split_indices[i+1]].strip()
                if not section_text:
                    continue
                
                # If a legal section is exceptionally large, split it with overlap
                if len(section_text) > CHUNK_SIZE * 1.5:
                    sub_chunks = fallback_splitter.split_text(section_text)
                    for sub in sub_chunks:
                        if sub.strip():
                            chunks.append({"page_number": page_num, "chunk_text": sub.strip()})
                else:
                    chunks.append({"page_number": page_num, "chunk_text": section_text})
        else:
            # Fallback to standard recursive chunking with overlap
            sub_chunks = fallback_splitter.split_text(text)
            for sub in sub_chunks:
                if sub.strip():
                    chunks.append({"page_number": page_num, "chunk_text": sub.strip()})

    return chunks