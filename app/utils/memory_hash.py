import hashlib
import re


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text.strip()


def compute_memory_hash(content: str, memory_type: str) -> str:
    normalized = normalize_text(content) + memory_type
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
