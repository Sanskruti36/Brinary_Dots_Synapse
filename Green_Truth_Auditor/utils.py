import re

buzzwords = [
    "eco-friendly", "natural", "green", "sustainable", "clean", "conscious",
    "planet-friendly", "pure", "all natural", "chemical-free", "non-toxic",
    "holistic", "biodegradable", "environmentally friendly", "better for the planet"
]

certification_terms = [
    "certified", "verified", "b-corp", "fair trade", "gots", "energy star",
    "carbon neutral", "organic", "epa", "third-party", "cruelty-free", "recyclable"
]

evidence_terms = [
    "tested", "study", "analysis", "clinical", "data", "research", "audit", "report",
    "organic", "carbon neutral", "renewable", "recyclable", "sustainable"
]

weak_claim_terms = [
    "virtually", "often", "helps", "may", "supports", "reduces", "lowers", "promotes",
    "up to", "derived from", "made with", "gentle", "soft", "lightweight", "contains"
]

measurement_terms = [
    "percent", "%", "kg", "tons", "reduction", "emission", "energy", "waste",
    "water", "footprint", "days", "years", "metric", "score", "rating"
]


def detect_buzzwords(sentence):
    sentence = sentence.lower()
    return [w for w in buzzwords if w in sentence]


def detect_evidence(sentence):
    sentence = sentence.lower()
    found = []
    for term in certification_terms + evidence_terms:
        if term in sentence and term not in found:
            found.append(term)

    if re.search(r"\b\d+(?:\.\d+)?%\b", sentence) or re.search(r"\b\d+(?:\.\d+)?\b", sentence):
        if "numeric data" not in found:
            found.append("numeric data")

    return found


def has_numbers(sentence):
    return bool(re.search(r"\d", sentence))


def calculate_score(buzz, classification, cert, has_data, evidence, valid_claim):
    score = 35

    if classification == "evidence-based claim":
        score += 35
    elif classification == "unsubstantiated claim":
        score += 5
    else:
        score -= 20

    if cert != "Not Found":
        score += 25
    else:
        score -= 5

    if has_data:
        score += 15

    if evidence:
        score += min(25, len(evidence) * 6)

    if buzz:
        score -= min(30, len(buzz) * 6)

    if valid_claim:
        score += 10

    return max(0, min(score, 100))


def get_risk_label(score):
    if score >= 80:
        return "Low risk of greenwashing"
    if score >= 60:
        return "Moderate risk of greenwashing"
    return "High risk of greenwashing"


def get_risk_color(score):
    if score >= 80:
        return "#2E7D32"
    if score >= 60:
        return "#F9A825"
    return "#C62828"


def generate_explanation(buzz, classification, cert, has_data, evidence, valid_claim):
    reasons = []

    if buzz:
        reasons.append("Contains marketing buzzwords")
    if classification == "marketing fluff":
        reasons.append("Claim lacks clear evidence")
    if classification == "unsubstantiated claim":
        reasons.append("Uses persuasive language without proof")
    if cert == "Not Found":
        reasons.append("No trusted certification found")
    if has_data:
        reasons.append("Includes numeric evidence")
    if evidence:
        reasons.append(f"Evidence detected: {', '.join(evidence)}")
    if valid_claim:
        reasons.append("Claim is supported by certification-related evidence")

    if not reasons:
        reasons.append("Claim appears well-supported and transparent")

    return reasons
