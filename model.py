def classify_sentence(sentence):
    sentence = sentence.lower()

    certification_terms = [
        "certified", "verified", "b-corp", "fair trade", "gots", "energy star",
        "carbon neutral", "organic", "epa", "third-party", "cruelty-free", "recyclable"
    ]

    evidence_terms = [
        "tested", "study", "analysis", "clinical", "data", "research", "audit", "report",
        "percent", "%", "kg", "tons", "reduction", "emission", "metric", "score", "rating"
    ]

    vague_terms = [
        "eco-friendly", "natural", "green", "sustainable", "clean", "conscious",
        "planet-friendly", "pure", "all natural", "chemical-free", "non-toxic",
        "better for the planet", "plant-based", "earth-friendly", "recycled",
        "recycled plastic", "recycle", "recycling", "reusable", "compostable",
        "reduce waste", "waste reduction", "circular"
    ]

    weak_terms = [
        "helps", "may", "can help", "supports", "designed to", "up to", "fragrance",
        "gentle", "soft", "lightweight", "made with", "contains"
    ]

    if any(term in sentence for term in certification_terms):
        return "evidence-based claim"

    if any(term in sentence for term in evidence_terms) and any(term in sentence for term in ["data", "research", "study", "%", "kg", "tons", "reduction"]):
        return "evidence-based claim"

    if any(term in sentence for term in weak_terms) and any(term in sentence for term in vague_terms):
        return "unsubstantiated claim"

    if any(term in sentence for term in vague_terms):
        return "unsubstantiated claim"

    return "marketing fluff"
