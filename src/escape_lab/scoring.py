"""Pure score rule. No clock, network or repository access."""


def _nonnegative_integer(value: int, name: str) -> None:
    if type(value) is not int:
        raise ValueError(f"{name} має бути цілим числом")
    if value < 0:
        raise ValueError(f"{name} не може бути від'ємним")


def calculate_score(elapsed_seconds: int, hints: int) -> int:
    _nonnegative_integer(elapsed_seconds, "elapsed_seconds")
    _nonnegative_integer(hints, "hints")
    remaining = 3600 - elapsed_seconds
    paid_hints = max(hints - 1, 0)
    return max(remaining - 120 * paid_hints, 0)


def eligible_for_record(hints: int) -> bool:
    _nonnegative_integer(hints, "hints")
    return hints <= 3
