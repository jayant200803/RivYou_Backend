"""
Relevance ranking engine for Rivyou product search.

Three-tier system:
  Tier 1 (0.70–1.00) — Category name matches query
  Tier 2 (0.40–0.69) — Tags contain the query term (but category doesn't match)
  Tier 3 (0.10–0.39) — Product name or description contains the query

Within each tier, sub-scores fine-tune the ordering.
"""


def _normalise(query: str) -> str:
    return query.strip().lower()


def _category_matches(category: str, query: str) -> bool:
    """True if the category contains the query as a substring."""
    return query in category.lower()


def _tag_match_score(tags_list: list[str], query: str) -> float:
    """
    Returns a 0–1 float reflecting tag match quality.
      1.0  → exact tag match  (tag == query)
      0.5  → partial match    (query in tag or tag in query)
      0.0  → no match
    Also returns the count of matching tags (for sub-sorting in Tier 1).
    """
    exact_hits = 0
    partial_hits = 0

    for tag in tags_list:
        if tag == query:
            exact_hits += 1
        elif query in tag or tag in query:
            partial_hits += 1

    total_tags = len(tags_list) if tags_list else 1
    score = (exact_hits * 1.0 + partial_hits * 0.5) / total_tags
    return min(score, 1.0), exact_hits + partial_hits


def _text_match_score(name: str, description: str, query: str) -> float:
    """Simple substring scoring for Tier 3."""
    name_lower = name.lower()
    desc_lower = description.lower()

    score = 0.0
    if query in name_lower:
        # Reward exact word boundary matches slightly more
        score += 0.6
    if query in desc_lower:
        score += 0.2
    return min(score, 1.0)


def compute_relevance(product, query: str) -> tuple[float, str]:
    """
    Returns (relevance_score: float, rank_reason: str) for a single product.

    Tier scores are anchored to non-overlapping ranges so Tier 1 always
    beats Tier 2, which always beats Tier 3.
    """
    q = _normalise(query)
    tags_list = product.get_tags_list()
    tag_score, tag_hits = _tag_match_score(tags_list, q)

    # ── Tier 1: category match ──────────────────────────────────────────
    if _category_matches(product.category, q):
        # Base 0.70; up to +0.30 from tag relevance inside the category
        score = 0.70 + (tag_score * 0.30)
        reason = "Category match"
        if tag_hits:
            reason += f" + {tag_hits} tag match(es)"
        return round(score, 4), reason

    # ── Tier 2: tag match (category doesn't match) ──────────────────────
    if tag_score > 0:
        # Base 0.40; up to +0.29 from tag quality
        score = 0.40 + (tag_score * 0.29)
        matched_tags = [t for t in tags_list if q in t or t in q]
        reason = f"Tag match ({', '.join(matched_tags[:3])})"
        return round(score, 4), reason

    # ── Tier 3: name / description match ────────────────────────────────
    text_score = _text_match_score(product.product_name, product.product_description, q)
    if text_score > 0:
        score = 0.10 + (text_score * 0.29)
        reason = "Name/description match"
        return round(score, 4), reason

    # No match at all
    return 0.0, "No match"


def rank_products(products, query: str):
    """
    Given a queryset/list of Product instances and a search query,
    return a list of (product, score, reason) tuples sorted by score descending.
    Filters out products with score == 0.
    """
    scored = []
    for product in products:
        score, reason = compute_relevance(product, query)
        if score > 0:
            scored.append((product, score, reason))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored
