from decimal import Decimal as D
import unittest
from grades import normalize_work, official, parse_grade
from planning import analyze, apply_predictions, suggest_plan


def example():
    return [{'name': 'КР', 'weight': '40', 'grade': '8'},
            {'name': 'Проект', 'weight': '40', 'grade': None},
            {'name': 'Экзамен', 'weight': '20', 'grade': None}]


class Calculations(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(official(D('7.499999999999')), 7)
        self.assertEqual(official(D('7.5')), 8)
        self.assertEqual(official(D('8.5')), 9)

    def test_units_and_input(self):
        row = {'name': 'КР', 'weight': '0,15', 'grade': ''}
        self.assertEqual(normalize_work(row, 'fraction')['weight'], '15')
        for value in ('11', '-1', 'NaN', 'Infinity', 'abc'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_grade(value)

    def test_zero_and_unknown(self):
        rows = [{'name': 'Итог', 'weight': '100', 'grade': '0'}]
        self.assertEqual(analyze(rows, 8)['maximum'], 0)
        rows[0]['grade'] = None
        self.assertEqual(analyze(rows, 8)['maximum'], 10)

    def test_fixed_exam(self):
        rows = example()
        plan = suggest_plan(rows, 8, {2: '6'})
        self.assertEqual(plan, {1: '7.75', 2: '6'})
        self.assertEqual(analyze(apply_predictions(rows, plan), 8)['earned'], D('7.5'))
        self.assertIsNone(suggest_plan(rows, 8, {2: '0'}))
        self.assertIsNone(rows[2]['grade'])

    def test_draft_finished_and_secured(self):
        self.assertEqual(analyze(example()[:2], 8)['status'], 'draft')
        self.assertEqual(suggest_plan([{'name': 'Итог', 'weight': '100', 'grade': '7.5'}], 8, {}), {})
        rows = [{'name': 'КР', 'weight': '80', 'grade': '10'},
                {'name': 'Экзамен', 'weight': '20', 'grade': None}]
        self.assertEqual(suggest_plan(rows, 8, {}), {1: '0'})

    def test_round_requirement_up(self):
        rows = [{'name': 'КР', 'weight': '30', 'grade': '7'},
                {'name': 'Проект', 'weight': '70', 'grade': None}]
        self.assertEqual(suggest_plan(rows, 8, {}), {1: '7.72'})
        rows[1]['weight'] = '71'
        with self.assertRaises(ValueError):
            analyze(rows, 8)
