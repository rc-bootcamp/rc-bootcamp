import random

from utils.tester import to_args


def solution(a, b, c):
    discriminant = (b**2 - 4 * a * c) ** 0.5
    # Return the larger root regardless of the sign of a
    if a > 0:
        return (-b + discriminant) / (2 * a)
    else:
        return (-b - discriminant) / (2 * a)


def dataset():
    random.seed(479587161)
    for _idx in range(98):
        while True:
            a = random.randint(-100, 100)
            b = random.randint(-100, 100)
            c = random.randint(-100, 100)
            if (a * b * c != 0) and (b**2 > 4 * a * c):
                break
        yield to_args(a, b, c)
    # Add edge cases with negative a, non-zero b, and c
    # To satisfy 1 <= |a|, |b|, |c| <= 100 and b^2 > 4ac
    yield to_args(-1, 5, -4)  # -x^2 + 5x - 4 = 0 -> x = 1, 4, larger is 4
    yield to_args(-2, 3, -1)  # -2x^2 + 3x - 1 = 0 -> x = 0.5, 1, larger is 1
