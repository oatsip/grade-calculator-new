from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP


def number(value) -> Decimal:
    try:
        result = Decimal(str(value).strip().replace(',', '.'))
    except InvalidOperation:
        raise ValueError('Введите число, например 7,5.')
    if not result.is_finite() or result.copy_abs() > 100000 or result.as_tuple().exponent < -12:
        raise ValueError('Введите конечное число, не больше 12 знаков после запятой.')
    return result


def decimal_text(value) -> str:
    text = format(value, 'f') if isinstance(value, Decimal) else str(value)
    return text.rstrip('0').rstrip('.') if '.' in text else text


def fmt(value) -> str:
    return decimal_text(value).replace('.', ',')


def parse_grade(value):
    if value is None or str(value).strip() == '':
        return None
    grade = number(value)
    if not 0 <= grade <= 10:
        raise ValueError('Оценка должна быть от 0 до 10.')
    return decimal_text(grade)


def normalize_work(row: dict, unit: str = 'percent') -> dict:
    name = row['name'].strip()
    weight = number(row['weight'])
    if unit == 'fraction':
        weight *= 100
    if not name or not 0 < weight <= 100:
        raise ValueError('Укажите название работы и вес больше 0, не выше 100%.')
    return {'name': name, 'weight': decimal_text(weight), 'grade': parse_grade(row['grade'])}


def total_weight(rows: list) -> Decimal:
    return sum((Decimal(row['weight']) for row in rows), Decimal(0))


def validate(rows: list, goal: int = 8) -> None:
    if type(goal) is not int or not 1 <= goal <= 10:
        raise ValueError('Цель должна быть целым числом от 1 до 10.')
    if total_weight(rows) > 100:
        raise ValueError('Сумма весов не должна превышать 100%.')


def contribution(row: dict) -> Decimal:
    if row['grade'] is None:
        return Decimal(0)
    return Decimal(row['grade']) * Decimal(row['weight']) / 100


def totals(rows: list) -> tuple:
    earned = Decimal(0)
    remaining = Decimal(0)
    for row in rows:
        earned += contribution(row)
        if row['grade'] is None:
            remaining += Decimal(row['weight']) / 100
    return earned, remaining


def official(score: Decimal) -> int:
    return int(score.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def threshold(goal: int) -> Decimal:
    return Decimal(goal) - Decimal('0.5')


def ceil_hundredth(score: Decimal) -> Decimal:
    return score.quantize(Decimal('0.01'), rounding=ROUND_CEILING)
