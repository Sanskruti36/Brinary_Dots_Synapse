knowledge_graph = {
    "GOTS": ["organic", "cotton", "textile", "recycled"],
    "Fair Trade": ["ethical", "labor"],
    "Energy Star": ["energy"]
}

def validate_claim(sentence, cert):
    sentence = sentence.lower()

    if cert in knowledge_graph:
        for keyword in knowledge_graph[cert]:
            if keyword in sentence:
                return True

    return False