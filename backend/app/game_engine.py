from collections import Counter


def majority(votes, eligible):
    threshold = len(eligible) // 2 + 1
    counts = Counter(votes[i] for i in eligible if i in votes)
    return threshold, next((k for k, n in counts.items() if n >= threshold), None)
