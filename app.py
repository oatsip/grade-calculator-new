from pathlib import Path
import streamlit as st

from charts import comparison_png
from grades import ceil_hundredth, contribution, decimal_text, fmt, normalize_work, number, official, parse_grade, threshold, total_weight
from planning import analyze, apply_predictions, compare_scenarios, make_scenario, suggest_plan
from storage import decode, encode, import_subjects, load, save

ROOT = Path(__file__).parent
st.set_page_config(page_title='Калькулятор оценки', page_icon='📘', layout='wide')
st.markdown('''<style>
.block-container{max-width:1180px;padding-top:2rem;padding-bottom:4rem}
[data-testid="stWidgetLabel"] p{font-size:1.05rem}
[data-testid="stMetric"]{background:#e5effb;border-radius:16px;padding:16px}
[data-testid="stSidebar"]{background:#edf3fb}
.stButton button,.stDownloadButton button{border-radius:10px;min-height:42px}
</style>''', unsafe_allow_html=True)


def go_to(key: str, space: str = 'Мои предметы') -> None:
    st.session_state.route = (key, space)
    st.session_state.pop('editor', None)
    st.rerun()


def field(kind: str, index='') -> str:
    return f"edit_{st.session_state.edit_id}_{kind}_{index}"


def open_editor(key: str, subject: dict) -> None:
    st.session_state.edit_id = st.session_state.get('edit_id', 0) + 1
    count = max(1, len(subject['rows']))
    st.session_state.editor = {'key': key, 'ids': list(range(count)), 'next': count, 'unit': 'percent'}
    st.session_state[field('name')] = subject['name']
    st.session_state[field('goal')] = subject['goal']
    st.session_state[field('unit')] = 'percent'
    for i, row in enumerate(subject['rows']):
        for kind in ('name', 'weight', 'grade'):
            st.session_state[field(kind, i)] = '' if row[kind] is None else str(row[kind])


def switch_units() -> None:
    editor = st.session_state.editor
    unit = st.session_state[field('unit')]
    converted = {}
    try:
        for i in editor['ids']:
            key = field('weight', i)
            value = st.session_state.get(key, '')
            if value.strip():
                converted[key] = decimal_text(number(value) * (100 if unit == 'percent' else number('0.01')))
    except ValueError:
        st.session_state[field('unit')] = editor['unit']
        st.session_state.unit_error = 'Исправьте веса перед сменой единиц.'
    else:
        st.session_state.update(converted)
        editor['unit'] = unit


def render_editor(key: str) -> None:
    editor = st.session_state.editor
    st.subheader('Новый предмет' if key == '__new__' else 'Изменить предмет')
    name = st.text_input('Название предмета', key=field('name'))
    goal = st.number_input('Цель в ведомости', 1, 10, key=field('goal'))
    st.radio('Единицы весов', ['percent', 'fraction'], key=field('unit'), horizontal=True,
             format_func=lambda value: 'Проценты' if value == 'percent' else 'Доли', on_change=switch_units)
    if 'unit_error' in st.session_state:
        st.warning(st.session_state.pop('unit_error'))
    st.caption('Будущую оценку оставьте пустой. Полученный ноль введите явно.')
    rows = []
    for i in editor['ids']:
        a, b, c, d = st.columns([3, 1, 1, .5], vertical_alignment='bottom')
        row_name = a.text_input('Работа', key=field('name', i))
        weight = b.text_input('Вес, %' if editor['unit'] == 'percent' else 'Вес, доля', key=field('weight', i))
        grade = c.text_input('Оценка', key=field('grade', i))
        if d.button('×', key=field('remove', i)):
            editor['ids'].remove(i)
            st.rerun()
        rows.append({'name': row_name, 'weight': weight, 'grade': grade})
    if st.button('＋ Работа'):
        editor['ids'].append(editor['next'])
        editor['next'] += 1
        st.rerun()
    try:
        assigned = sum(number(row['weight']) for row in rows if row['weight'].strip())
        assigned *= 100 if editor['unit'] == 'fraction' else 1
        st.caption(f'Сумма весов: {fmt(assigned)}% из 100%.')
    except ValueError:
        st.caption('Исправьте числа, чтобы увидеть сумму весов.')
    a, b = st.columns(2)
    if a.button('Сохранить предмет', type='primary'):
        try:
            normalized = [normalize_work(row, editor['unit']) for row in rows]
            saved = save(name, normalized, goal, None if key == '__new__' else key)
        except (ValueError, OSError) as error:
            st.error(str(error))
        else:
            go_to(saved)
    if b.button('Отмена'):
        if key == '__new__':
            go_to(next(iter(load()), '__new__'))
        st.session_state.pop('editor')
        st.rerun()


def goal_message(info: dict, goal: int) -> None:
    status = info['status']
    if status == 'draft':
        st.info('Это черновик. Для максимума и проверки цели распределите все 100% весов.')
    elif status == 'finished':
        st.info(f"Все работы оценены. Итог {fmt(info['earned'])} → {official(info['earned'])} в ведомости.")
    elif status == 'secured':
        st.success(f'Оценка {goal} уже обеспечена, даже при нулях за оставшиеся работы.')
    elif status == 'impossible':
        st.warning(f"Цель недостижима. Максимум {fmt(info['maximum'])} → {official(info['maximum'])}.")
    else:
        st.info(f"Для цели {goal} нужен средневзвешенный балл от {fmt(ceil_hundredth(info['needed']))}.")


def render_comparison(rows: list, goal: int, state: dict, key: str, predictions: dict) -> None:
    st.subheader('Сравнение сценариев')
    name = st.text_input('Название сценария', value='Сценарий 1', max_chars=40, key='name_' + key)
    st.caption('Сохраните вариант, измените прогнозы и добавьте следующий. Повторное название заменяет вариант.')
    if st.button('Добавить в сравнение', key='add_' + key):
        try:
            scenario = make_scenario(name, rows, predictions)
            if scenario['name'].casefold() == 'реальные оценки':
                raise ValueError('Название «Реальные оценки» занято исходными данными.')
            snapshots = state['comparisons']
            old = next((i for i, item in enumerate(snapshots) if item['name'].casefold() == name.strip().casefold()), None)
            if old is not None:
                snapshots[old] = scenario
            elif len(snapshots) < 6:
                snapshots.append(scenario)
            else:
                raise ValueError('Для сравнения можно добавить до 6 сценариев.')
        except ValueError as error:
            st.warning(str(error))
    if not state['comparisons']:
        return
    scenarios = [make_scenario('Реальные оценки', rows, {})] + state['comparisons']
    results = compare_scenarios(rows, goal, scenarios)
    png = comparison_png(results, goal)
    st.image(png, width='stretch')
    st.caption('Тёмная часть — заданный вклад, светлая — диапазон пустых работ при оценках 0–10. '
               'Пунктир — порог цели до округления. ≈ отмечает сокращённую подпись; точные значения — в таблице.')
    statuses = {'achieved': 'Цель достигнута', 'missed': 'Ниже цели', 'secured': 'Цель обеспечена',
                'possible': 'Цель достижима', 'impossible': 'Цель недостижима'}
    st.table([{'Сценарий': item['name'], 'Минимум': fmt(item['minimum']), 'Максимум': fmt(item['maximum']),
               'В ведомости': f"{item['official_minimum']}–{item['official_maximum']}",
               'Цель': statuses[item['status']]} for item in results])
    with st.expander('Какие оценки вошли в сравнение'):
        for item in state['comparisons']:
            st.write(item['name'])
            st.table(apply_predictions(rows, item['predictions']))
    st.download_button('Скачать график PNG', png, 'scenario-comparison.png', 'image/png')
    selected = st.selectbox('Сценарий для удаления', [item['name'] for item in state['comparisons']], key='delete_' + key)
    if st.button('Удалить из сравнения'):
        state['comparisons'] = [item for item in state['comparisons'] if item['name'] != selected]
        st.rerun()


def render_scenario(subject: dict, key: str) -> None:
    rows, goal = subject['rows'], subject['goal']
    states = st.session_state.setdefault('scenarios', {})
    if key not in states or states[key]['source'] != subject:
        version = states.get(key, {}).get('version', 0) + 1
        states[key] = {'source': subject, 'grades': {}, 'fixed': {}, 'comparisons': [], 'version': version}
    state = states[key]
    pending = [i for i, row in enumerate(rows) if row['grade'] is None]
    predictions, fixed = {}, {}
    invalid = False
    st.subheader('Что, если?')
    for i in pending:
        a, b, c = st.columns([3, 1, 1])
        a.write(f"{rows[i]['name']} · {fmt(rows[i]['weight'])}%")
        prefix = f"{key}_{state['version']}_{i}"
        text = b.text_input('Прогноз · ' + rows[i]['name'], value=state['grades'].get(i, ''), key='guess_' + prefix)
        locked = c.checkbox('Зафиксировать', value=state['fixed'].get(i, False), key='fixed_' + prefix)
        state['grades'][i], state['fixed'][i] = text, locked
        try:
            predictions[i] = parse_grade(text)
            if locked:
                if predictions[i] is None:
                    raise ValueError('Сначала введите оценку для фиксации.')
                fixed[i] = predictions[i]
        except ValueError as error:
            st.error(str(error))
            invalid = True
    a, b = st.columns(2)
    if a.button('Подобрать для цели', type='primary', disabled=invalid):
        plan = suggest_plan(rows, goal, fixed)
        if plan is None:
            st.warning('При зафиксированных оценках цель недостижима.')
        else:
            state['grades'] = {i: fmt(value) for i, value in plan.items()}
            state['version'] += 1
            st.rerun()
    if b.button('Очистить сценарий'):
        state['grades'], state['fixed'] = {}, {}
        state['version'] += 1
        st.rerun()
    if invalid:
        return
    trial = analyze(apply_predictions(rows, predictions), goal)
    if trial['remaining']:
        st.write(f"Возможный итог: {fmt(trial['earned'])}–{fmt(trial['maximum'])} · в ведомости {official(trial['earned'])}–{official(trial['maximum'])}")
    else:
        st.write(f"Расчётный итог: {fmt(trial['earned'])} → в ведомости {official(trial['earned'])}")
    if fixed:
        st.caption('Условия подбора: реальные оценки + зафиксированные прогнозы.')
        goal_message(analyze(apply_predictions(rows, fixed), goal), goal)
    render_comparison(rows, goal, state, key, predictions)


def sidebar_files(subjects: dict) -> None:
    with st.sidebar.expander('Резервная копия и импорт'):
        st.download_button('Скачать мои предметы', encode(subjects), 'subjects-backup.json', 'application/json')
        uploaded = st.file_uploader('Добавить предметы из JSON', type=['json'])
        unit = st.radio('Веса в загружаемом файле', ['percent', 'fraction'],
                        format_func=lambda value: 'Проценты' if value == 'percent' else 'Доли')
        if uploaded is not None:
            try:
                incoming = decode(uploaded.getvalue().decode('utf-8-sig'), unit)
                st.write('Будут добавлены: ' + ', '.join(item['name'] for item in incoming.values()))
                if st.button('Добавить копии предметов'):
                    import_subjects(incoming)
                    st.rerun()
            except (ValueError, OSError, UnicodeError) as error:
                st.error(str(error))


try:
    subjects = load()
except (ValueError, OSError, UnicodeError) as error:
    st.error(f'Не удалось открыть личные предметы: {error}')
    st.stop()
try:
    examples = load(ROOT / 'examples' / 'subjects.json')
except (ValueError, OSError, UnicodeError):
    examples = {}

if 'route' in st.session_state:
    st.session_state.picker, st.session_state.space = st.session_state.pop('route')
space = st.sidebar.radio('Раздел', ['Мои предметы', 'Учебные примеры'], key='space')
is_demo = space == 'Учебные примеры'
collection = examples if is_demo else subjects
options = list(collection) if is_demo else list(collection) + ['__new__']
sidebar_files(subjects)
if not options:
    st.info('Учебные примеры отсутствуют. Можно работать с личными предметами.')
    st.stop()
if st.session_state.get('picker') not in options:
    st.session_state.picker = options[0]
key = st.sidebar.radio('Предметы', options, key='picker',
                       format_func=lambda value: '＋ Добавить предмет' if value == '__new__' else collection[value]['name'])
if st.session_state.get('editor') and (st.session_state.editor['key'] != key or is_demo):
    st.session_state.pop('editor')
if key == '__new__':
    if 'editor' not in st.session_state:
        open_editor(key, {'name': '', 'goal': 8, 'rows': []})
    render_editor(key)
    st.stop()
subject = collection[key]
st.title(subject['name'])
if is_demo:
    st.caption('Учебный пример · личные предметы не изменяются')
    if st.button('Добавить себе копию'):
        import_subjects({key: subject})
        go_to(next(reversed(load())))
elif st.button('Изменить предмет'):
    open_editor(key, subject)
if 'editor' in st.session_state:
    render_editor(key)
    st.stop()
rows, goal = subject['rows'], subject['goal']
info = analyze(rows, goal)
a, b, c = st.columns(3)
a.metric('Уже заработано', fmt(info['earned']))
b.metric('Максимальный итог', '—' if info['maximum'] is None else f"{fmt(info['maximum'])} → {official(info['maximum'])}")
c.metric('Цель в ведомости', str(goal))
st.caption(f"Вес: {fmt(total_weight(rows))}% · ещё не оценено: {fmt(info['remaining'] * 100)}% · порог цели: {fmt(threshold(goal))}")
goal_message(info, goal)
if info['complete_weights'] and info['remaining']:
    render_scenario(subject, ('demo_' if is_demo else 'my_') + key)
st.subheader('Работы и реальные оценки')
st.table([{'Работа': row['name'], 'Вес': fmt(row['weight']) + '%',
           'Оценка': '—' if row['grade'] is None else fmt(row['grade']),
           'Вклад': '—' if row['grade'] is None else fmt(contribution(row))} for row in rows])
