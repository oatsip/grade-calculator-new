import json
import os
from pathlib import Path
from grades import normalize_work, validate

DATA = Path(os.environ.get('GRADE_CALCULATOR_DATA', Path(__file__).parent / 'data' / 'subjects.json'))


def decode(text: str, unit: str = 'percent') -> dict:
    try:
        subjects = json.loads(text)
        names = set()
        for subject in subjects.values():
            name = subject['name'].strip()
            if not name or name.casefold() in names:
                raise ValueError('Названия предметов должны быть заполнены и различаться.')
            names.add(name.casefold())
            subject['name'] = name
            subject['rows'] = [normalize_work(row, unit) for row in subject['rows']]
            validate(subject['rows'], subject['goal'])
        return subjects
    except (AttributeError, KeyError, TypeError, json.JSONDecodeError):
        raise ValueError('Не удалось прочитать структуру JSON. Проверьте файл предметов.')


def load(path: Path = DATA) -> dict:
    if not path.exists():
        return {}
    return decode(path.read_text(encoding='utf-8-sig'))


def encode(subjects: dict) -> str:
    return json.dumps(subjects, ensure_ascii=False, indent=2)


def write(subjects: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(encode(subjects), encoding='utf-8')
    temporary.replace(path)


def save(name: str, rows: list, goal: int, subject_id=None, path: Path = DATA) -> str:
    subjects = load(path)
    key = subject_id
    if key is None:
        key = str(len(subjects) + 1)
        while key in subjects:
            key = str(int(key) + 1)
    subjects[key] = {'name': name, 'rows': rows, 'goal': goal}
    checked = decode(encode(subjects))
    write(checked, path)
    return key


def import_subjects(incoming: dict, path: Path = DATA) -> int:
    incoming = decode(encode(incoming))
    current = load(path)
    if not incoming:
        raise ValueError('В файле нет предметов.')
    if path.exists():
        path.with_suffix('.bak').write_bytes(path.read_bytes())
    names = {subject['name'].casefold() for subject in current.values()}
    for subject in incoming.values():
        name = subject['name']
        index = 1
        while name.casefold() in names:
            name = f"{subject['name']} (импорт {index})"
            index += 1
        names.add(name.casefold())
        key = str(len(current) + 1)
        while key in current:
            key = str(int(key) + 1)
        current[key] = dict(subject, name=name)
    write(current, path)
    return len(incoming)
