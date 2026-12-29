from math import floor


def score(correct, credits, remaining):
    return 500 + 50 * credits + 2 * floor(max(0, remaining)) if correct else 0
