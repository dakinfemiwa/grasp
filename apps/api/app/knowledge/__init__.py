from functools import lru_cache

from app.knowledge.schema import Knowledge, KnowledgeError, load_knowledge


@lru_cache
def get_knowledge() -> Knowledge:
    return load_knowledge()


__all__ = ["Knowledge", "KnowledgeError", "get_knowledge", "load_knowledge"]
