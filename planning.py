from decimal import Decimal
from grades import ceil_hundredth, decimal_text, official, parse_grade, threshold, total_weight, totals, validate


def analyze(rows: list, goal: int) -> dict:
    validate(rows, goal)
    earned, remaining = totals(rows)
    complete = total_weight(rows) == 100
    maximum = earned + 10 * remaining if complete else None
    needed = None
    if complete and remaining:
        needed = max(Decimal(0), threshold(goal) - earned) / remaining
    if not complete:
        status = 'draft'
    elif remaining == 0:
        status = 'finished'
    elif earned >= threshold(goal):
        status = 'secured'
    elif maximum < threshold(goal):
        status = 'impossible'
    else:
        status = 'possible'
    return {'earned': earned, 'remaining': remaining, 'maximum': maximum,
            'needed': needed, 'complete_weights': complete, 'status': status}


def apply_predictions(rows: list, predictions: dict) -> list:
    result = [row.copy() for row in rows]
    for index, value in predictions.items():
        if type(index) is not int or not 0 <= index < len(rows):
            raise ValueError('Неизвестная работа в прогнозе.')
        if rows[index]['grade'] is not None:
            raise ValueError('Прогноз не может заменить реальную оценку.')
        result[index]['grade'] = parse_grade(value)
    return result


def suggest_plan(rows: list, goal: int, fixed: dict):
    trial = apply_predictions(rows, fixed)
    info = analyze(trial, goal)
    if not info['complete_weights']:
        raise ValueError('Для подбора нужны все 100% весов.')
    if info['maximum'] < threshold(goal):
        return None
    value = ceil_hundredth(info['needed']) if info['remaining'] else Decimal(0)
    plan = {}
    for index, row in enumerate(rows):
        if row['grade'] is None:
            grade = trial[index]['grade']
            plan[index] = grade if grade is not None else decimal_text(value)
    return plan


def make_scenario(name: str, rows: list, predictions: dict) -> dict:
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError('Название сценария: от 1 до 40 символов.')
    trial = apply_predictions(rows, predictions)
    values = {i: trial[i]['grade'] for i in predictions}
    return {'name': name, 'predictions': values}


def compare_scenarios(rows: list, goal: int, scenarios: list) -> list:
    if total_weight(rows) != 100:
        raise ValueError('Для сравнения нужны все 100% весов.')
    result = []
    names = set()
    for scenario in scenarios:
        name = scenario['name']
        if name.casefold() in names:
            raise ValueError('Названия сценариев должны различаться.')
        names.add(name.casefold())
        info = analyze(apply_predictions(rows, scenario['predictions']), goal)
        low, high = info['earned'], info['maximum']
        complete = info['remaining'] == 0
        if low >= threshold(goal):
            status = 'achieved' if complete else 'secured'
        elif high < threshold(goal):
            status = 'missed' if complete else 'impossible'
        else:
            status = 'possible'
        result.append({'name': name, 'minimum': low, 'maximum': high, 'complete': complete,
                       'official_minimum': official(low), 'official_maximum': official(high), 'status': status})
    return result
