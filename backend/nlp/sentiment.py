NEG = {"slow","bug","crash","lag","issue","broken","bad","hate","missing","problem","error","fail","hard","confusing"}
POS = {"fast","love","great","amazing","nice","excellent","smooth","easy","happy","quick"}


def polarity_score(text: str) -> float:
    words = [w.lower().strip(".,!?:;") for w in text.split()]
    if not words: return 0.0
    pos = sum(1 for w in words if w in POS)
    neg = sum(1 for w in words if w in NEG)
    return (pos - neg) / max(1, len(words))
