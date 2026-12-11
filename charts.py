from io import BytesIO
from textwrap import fill
from decimal import Decimal
from matplotlib.figure import Figure
from grades import fmt, threshold


def plot_number(value: Decimal) -> str:
    text = f'{value:.2f}'
    return ('' if Decimal(text) == value else '≈') + text.replace('.', ',')


def comparison_figure(results: list, goal: int) -> Figure:
    figure = Figure(figsize=(10, max(3, len(results) * .9 + 1.4)), layout='constrained')
    ax = figure.subplots()
    for i, item in enumerate(results):
        low, high = float(item['minimum']), float(item['maximum'])
        ax.barh(i, low, color='#466DAB', height=.4)
        label = f"{plot_number(item['minimum'])} → {item['official_minimum']}"
        if low != high:
            ax.barh(i, high - low, left=low, color='#C5D8F2', height=.4)
            label = f"{plot_number(item['minimum'])}–{plot_number(item['maximum'])} → {item['official_minimum']}–{item['official_maximum']}"
        ax.text(.05, i - .3, label, fontsize=11)
    ax.axvline(float(threshold(goal)), color='#202F46', linestyle='--', label=f'Порог цели {goal}: {fmt(threshold(goal))}')
    ax.set_yticks(range(len(results)), [fill(item['name'], 24) for item in results])
    ax.set_ylim(len(results) - .4, -.7)
    ax.set_xlim(0, 10.1)
    ax.set_xticks(range(11))
    ax.set_xlabel('Расчётный итог → оценка в ведомости')
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1), frameon=False)
    ax.grid(axis='x', alpha=.2)
    return figure


def comparison_png(results: list, goal: int) -> bytes:
    figure = comparison_figure(results, goal)
    output = BytesIO()
    figure.savefig(output, format='png', dpi=150)
    figure.clear()
    return output.getvalue()
