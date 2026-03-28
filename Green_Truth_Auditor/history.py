history_data = []

def save_history(text, score, risk):
    history_data.append({
        "input": text[:50],
        "score": score,
        "risk": risk
    })

def get_history():
    return history_data
