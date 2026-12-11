from decimal import Decimal as D
import unittest
from planning import compare_scenarios, make_scenario
from test_calculations import example


class Scenarios(unittest.TestCase):
    def test_complete_comparison(self):
        rows = example()
        variants = [make_scenario('Первый', rows, {1: '7.75', 2: '6'}),
                    make_scenario('Второй', rows, {1: '7', 2: '6'})]
        results = compare_scenarios(rows, 8, variants)
        self.assertEqual([item['minimum'] for item in results], [D('7.5'), D('7.2')])
        self.assertEqual([item['status'] for item in results], ['achieved', 'missed'])

    def test_partial_interval(self):
        rows = example()
        result = compare_scenarios(rows, 8, [make_scenario('Экзамен 6', rows, {2: '6'})])[0]
        self.assertEqual((result['minimum'], result['maximum']), (D('4.4'), D('8.4')))
        self.assertEqual(result['status'], 'possible')

    def test_independent_snapshot(self):
        rows, values = example(), {1: '7.75'}
        snapshot = make_scenario('Первый', rows, values)
        values[1] = '0'
        self.assertEqual(snapshot['predictions'][1], '7.75')
        self.assertIsNone(rows[1]['grade'])

    def test_invalid_scenario(self):
        rows = example()
        with self.assertRaises(ValueError):
            make_scenario('Первый', rows, {0: '5'})
        with self.assertRaises(ValueError):
            compare_scenarios(rows, 8, [make_scenario('А', rows, {}), make_scenario('а', rows, {})])
