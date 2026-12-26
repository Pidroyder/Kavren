import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from models.fitness import (
    CALCULATORS,
    CATEGORICAL_FIELDS,
    FIELD_ORDER,
    FIELD_SPECS,
    METRIC_ORDER,
    AppSettings,
    CalculationResult,
)
from repositories.fitness_repository import FitnessRepository
from services.fitness_calculator import API_BASE_URL, FitnessCalculator
from services.localization import (
    TRANSLATIONS,
    detect_system_language,
    format_datetime,
    format_number,
    resolve_language,
    translate,
)

RESPONSE_SAMPLES = {
    '/bmi': {'bmi': 22.86, 'category': 'normal'},
    '/ideal-weight': {'ideal_weight_kg': 70.5, 'adjusted_weight_kg': 70.5},
    '/body-fat': {'body_fat_pct': 12.9},
    '/bmr': {'bmr_kcal': 1674, 'formula': 'mifflin_st_jeor'},
    '/tdee': {
        'bmr_kcal': 1674,
        'tdee_kcal': 2594,
        'activity_multiplier': 1.55,
        'formula': 'mifflin_st_jeor',
    },
    '/calorie-target': {
        'tdee_kcal': 2594,
        'adjustment_kcal': -500,
        'target_kcal': 2094,
    },
    '/macros': {
        'protein_g': 131,
        'carbs_g': 236,
        'fat_g': 70,
        'split': 'balanced',
    },
    '/protein': {'protein_g': 112, 'g_per_kg': 1.6},
    '/water': {'water_ml': 2450, 'ml_per_kg': 35},
}

FULL_FORM = {
    'sex': 'male',
    'age': '25',
    'weight_kg': '70',
    'height_cm': '175',
    'neck_cm': '38',
    'waist_cm': '80',
    'hip_cm': '95',
    'activity': 'moderate',
    'activity_water': 'active',
    'goal': 'lose',
    'goal_protein': 'build_muscle',
    'formula': '',
    'body_fat_pct': '',
    'calories': '',
    'split': '',
}


class FakeResponse:
    def __init__(self, payload=None, status_code=200, headers=None):
        self.payload = payload or {}
        self.status_code = status_code
        self.headers = headers or {}

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses=None, error=None):
        self.responses = dict(responses or RESPONSE_SAMPLES)
        self.error = error
        self.requests = []

    def get(self, url, params=None, timeout=None):
        endpoint = '/' + url.rsplit('/', 1)[-1]
        self.requests.append((endpoint, dict(params or {}), timeout))
        if self.error is not None:
            raise self.error
        status_code = self.responses[endpoint].get('_status', 200)
        payload = {
            key: value
            for key, value in self.responses[endpoint].items()
            if key != '_status'
        }
        return FakeResponse(payload, status_code)


class SpecAndLocalizationTest(unittest.TestCase):
    def test_all_nine_calculators_are_defined(self):
        self.assertEqual(len(CALCULATORS), 9)
        for name, spec in CALCULATORS.items():
            self.assertTrue(spec.endpoint.startswith('/'))
            self.assertIn('calc_' + name, TRANSLATIONS)
            for field_name in spec.required_fields + spec.optional_fields:
                self.assertIn(field_name, FIELD_SPECS)
            for param_name, field_name in spec.param_map.items():
                self.assertIn(param_name, spec.required_fields)
                self.assertIn(field_name, FIELD_SPECS)
            for metric_key in spec.metric_keys:
                self.assertIn(metric_key, spec.result_fields)
                self.assertIn(metric_key, METRIC_ORDER)
        self.assertEqual(set(METRIC_ORDER), {
            key for spec in CALCULATORS.values()
            for key in spec.metric_keys
        })

    def test_translations_match_between_languages(self):
        for key, values in TRANSLATIONS.items():
            self.assertIn('ru', values, key)
            self.assertIn('en', values, key)
            self.assertTrue(values['ru'], key)
            self.assertTrue(values['en'], key)
        for field_name in FIELD_ORDER:
            self.assertIn(FIELD_SPECS[field_name].label_key, TRANSLATIONS)
        for metric_key in METRIC_ORDER:
            self.assertIn('metric_' + metric_key, TRANSLATIONS)
        for field_name in CATEGORICAL_FIELDS:
            self.assertIn('label_' + field_name, TRANSLATIONS)
        self.assertEqual(
            translate('nav_statistics', 'ru'), 'Статистика'
        )
        self.assertEqual(translate('nav_statistics', 'en'), 'Statistics')
        self.assertEqual(
            translate('missing_params', 'en', params='age'),
            'Missing: age',
        )

    def test_language_detection_and_formatting(self):
        self.assertIn(detect_system_language(), ('ru', 'en'))
        self.assertEqual(resolve_language('system'),
                         detect_system_language())
        self.assertEqual(resolve_language('ru'), 'ru')
        self.assertEqual(resolve_language('unknown'), 'en')
        self.assertEqual(format_number(22.0), '22')
        self.assertEqual(format_number(22.86), '22.86')
        self.assertEqual(format_number(None), '')
        self.assertEqual(format_datetime('2026-12-22T14:05:00'),
                         '22.12.26 14:05')


class FitnessCalculatorTest(unittest.TestCase):
    def setUp(self):
        self.session = FakeSession()
        self.calculator = FitnessCalculator(
            session=self.session, request_delay=0
        )

    def test_clean_inputs_accepts_valid_and_rejects_invalid(self):
        cleaned, errors = self.calculator.clean_inputs({
            'weight_kg': '70,5',
            'age': '25',
            'sex': 'male',
        }, 'en')
        self.assertEqual(cleaned, {
            'weight_kg': 70.5, 'age': 25, 'sex': 'male'
        })
        self.assertEqual(errors, [])
        cleaned, errors = self.calculator.clean_inputs({
            'weight_kg': 'abc',
            'height_cm': '50',
            'sex': 'unknown',
        }, 'en')
        self.assertEqual(cleaned, {})
        self.assertEqual(len(errors), 3)

    def test_calculate_all_runs_every_calculator(self):
        report = self.calculator.calculate_all(dict(FULL_FORM), 'en')
        self.assertEqual(len(report.results), 9)
        self.assertEqual(report.errors, {})
        self.assertEqual(report.skipped, {})
        self.assertEqual(report.field_errors, [])
        requests_by_endpoint = {
            endpoint: params
            for endpoint, params, _timeout in self.session.requests
        }
        self.assertEqual(
            requests_by_endpoint['/protein']['goal'], 'build_muscle'
        )
        self.assertEqual(requests_by_endpoint['/water']['activity'], 'active')
        self.assertEqual(requests_by_endpoint['/macros']['calories'], 2094)
        self.assertEqual(
            requests_by_endpoint['/bmr']['body_fat_pct'], 12.9
        )
        self.assertEqual(
            requests_by_endpoint['/ideal-weight']['weight_kg'], 70
        )
        bmi_result = next(
            result for result in report.results if result.calculator == 'bmi'
        )
        self.assertEqual(bmi_result.values['bmi'], 22.86)
        self.assertEqual(bmi_result.values['category'], 'normal')

    def test_calculate_all_skips_incomplete_calculators(self):
        form = dict(FULL_FORM)
        form.update({
            'sex': '', 'age': '', 'neck_cm': '', 'waist_cm': '',
            'hip_cm': '', 'activity': '', 'activity_water': '',
            'goal': '', 'goal_protein': '',
        })
        report = self.calculator.calculate_all(form, 'en')
        self.assertEqual(
            {result.calculator for result in report.results},
            {'bmi'},
        )
        self.assertIn('ideal_weight', report.skipped)
        self.assertIn('bmr', report.skipped)
        self.assertIn('body_fat', report.skipped)
        self.assertEqual(len(self.session.requests), 1)

    def test_female_body_fat_requires_hip_circumference(self):
        form = dict(FULL_FORM)
        form['sex'] = 'female'
        form['hip_cm'] = ''
        report = self.calculator.calculate_all(form, 'en')
        self.assertIn('body_fat', report.skipped)
        self.assertIn('hip_cm', report.skipped['body_fat'])
        form['hip_cm'] = '95'
        report = self.calculator.calculate_all(form, 'en')
        self.assertNotIn('body_fat', report.skipped)

    def test_calorie_target_ignores_unsupported_formula(self):
        form = dict(FULL_FORM)
        form['formula'] = 'katch_mcardle'
        report = self.calculator.calculate_all(form, 'en')
        self.assertEqual(report.errors, {})
        requests_by_endpoint = {
            endpoint: params
            for endpoint, params, _timeout in self.session.requests
        }
        self.assertEqual(
            requests_by_endpoint['/bmr']['formula'], 'katch_mcardle'
        )
        self.assertNotIn('formula', requests_by_endpoint['/calorie-target'])

    def test_api_validation_error_is_reported(self):
        self.session.responses['/bmi'] = {
            '_status': 400,
            'type': 'https://nutraplanner.com/developers',
            'title': 'Invalid query parameters',
            'errors': [
                {'parameter': 'weight_kg', 'message': 'Required'}
            ],
        }
        report = self.calculator.calculate_all(dict(FULL_FORM), 'en')
        self.assertIn('bmi', report.errors)
        self.assertIn('weight_kg: Required', report.errors['bmi'])

    def test_rate_limit_and_network_errors_are_reported(self):
        self.session.responses['/bmi'] = {
            '_status': 429, 'title': 'Too Many Requests'
        }
        report = self.calculator.calculate_all(dict(FULL_FORM), 'en')
        self.assertIn('bmi', report.errors)
        self.assertIn('Too many requests', report.errors['bmi'])
        network_session = FakeSession(
            error=ConnectionError('connection refused')
        )
        calculator = FitnessCalculator(
            session=network_session, request_delay=0
        )
        with patch('services.fitness_calculator.requests.RequestException',
                   ConnectionError):
            report = calculator.calculate_all(dict(FULL_FORM), 'en')
        self.assertEqual(len(report.results), 0)
        self.assertIn('Cannot reach the API',
                      next(iter(report.errors.values())))


class FitnessRepositoryTest(unittest.TestCase):
    def setUp(self):
        self.repository = FitnessRepository(':memory:')

    def tearDown(self):
        self.repository.close()

    def make_result(self, calculator, values, created_at=None):
        result = CalculationResult(
            calculator=calculator, values=values, inputs={'sex': 'male'}
        )
        return self.repository.save_result(result, created_at)

    def test_save_and_read_metric_history(self):
        self.make_result(
            'bmi', {'bmi': 22.86, 'category': 'normal'},
            '2026-12-20T10:00:00',
        )
        self.make_result(
            'bmi', {'bmi': 23.5, 'category': 'normal'},
            '2026-12-22T10:00:00',
        )
        history = self.repository.get_metric_history('bmi')
        self.assertEqual([point.value for point in history], [22.86, 23.5])
        self.assertEqual(
            [point.created_at for point in history],
            ['2026-12-20T10:00:00', '2026-12-22T10:00:00'],
        )
        self.assertEqual(
            {point.calculator for point in history}, {'bmi'}
        )
        self.assertEqual(self.repository.get_available_metrics(), ['bmi'])

    def test_non_numeric_and_null_metrics_are_not_saved(self):
        self.make_result(
            'ideal_weight',
            {'ideal_weight_kg': 70.5, 'adjusted_weight_kg': None},
            '2026-12-22T10:00:00',
        )
        self.assertEqual(self.repository.get_available_metrics(),
                         ['ideal_weight_kg'])
        calculations = self.repository.get_calculations()
        self.assertEqual(len(calculations), 1)
        self.assertEqual(calculations[0]['values'],
                         {'ideal_weight_kg': 70.5})

    def test_settings_persistence_and_clear_history(self):
        self.assertEqual(
            self.repository.get_settings(), AppSettings('system', 'Dark')
        )
        self.repository.save_settings(AppSettings('ru', 'Light'))
        self.assertEqual(
            self.repository.get_settings(), AppSettings('ru', 'Light')
        )
        self.make_result('bmi', {'bmi': 22.86}, '2026-12-22T10:00:00')
        self.repository.clear_history()
        self.assertEqual(self.repository.get_calculations(), [])
        self.assertEqual(self.repository.get_available_metrics(), [])
        self.assertEqual(
            self.repository.get_settings(), AppSettings('ru', 'Light')
        )

    def test_api_base_url(self):
        self.assertTrue(API_BASE_URL.endswith('/calculators'))


if __name__ == '__main__':
    unittest.main()
