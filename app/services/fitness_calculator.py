import time

import requests

from models.fitness import (
    CALCULATORS,
    CATEGORICAL_FIELDS,
    FIELD_ORDER,
    FIELD_SPECS,
    CalculationReport,
    CalculationResult,
)
from services.localization import translate

API_BASE_URL = 'https://nutraplanner.com/api/public/v1/calculators'
REQUEST_TIMEOUT = 10
REQUEST_DELAY = 0.12


class CalculationError(Exception):
    '''Ошибка запроса к API калькулятора.'''
    def __init__(self, message_key, detail=''):
        super().__init__(detail or message_key)
        self.message_key = message_key
        self.detail = detail


class FitnessCalculator:
    '''Рассчитывает все показатели через публичный API.'''
    def __init__(self, session=None, request_delay=REQUEST_DELAY):
        self.session = session or requests
        self.request_delay = request_delay

    def clean_inputs(self, raw_values, language='en'):
        cleaned = {}
        errors = []
        for field_name in FIELD_ORDER:
            raw = raw_values.get(field_name)
            if raw is None or str(raw).strip() == '':
                continue
            spec = FIELD_SPECS[field_name]
            label = translate(spec.label_key, language)
            if spec.kind == 'number':
                try:
                    value = float(str(raw).strip().replace(',', '.'))
                except ValueError:
                    errors.append(
                        translate('validation_number', language, label=label)
                    )
                    continue
                if value < spec.minimum or value > spec.maximum:
                    errors.append(
                        translate(
                            'validation_range',
                            language,
                            label=label,
                            minimum=spec.minimum,
                            maximum=spec.maximum,
                        )
                    )
                    continue
                cleaned[field_name] = (
                    int(value) if value.is_integer() else value
                )
            elif raw in spec.options:
                cleaned[field_name] = raw
            else:
                errors.append(
                    translate('validation_option', language, label=label)
                )
        return cleaned, errors

    def resolve_dependency(self, param_name, calculator_name, computed):
        if param_name == 'calories' and calculator_name == 'macros':
            return computed.get('calorie_target', {}).get('target_kcal')
        if param_name == 'body_fat_pct':
            return computed.get('body_fat', {}).get('body_fat_pct')
        return None

    def build_query(self, name, cleaned, computed):
        spec = CALCULATORS[name]
        query = {}
        missing = []
        for param_name in spec.required_fields + spec.optional_fields:
            field_name = spec.param_map.get(param_name, param_name)
            value = cleaned.get(field_name)
            if value is None:
                value = self.resolve_dependency(param_name, name, computed)
            allowed_options = spec.option_overrides.get(param_name)
            if allowed_options and value not in allowed_options:
                value = None
            if value is None:
                if param_name in spec.required_fields:
                    missing.append(param_name)
                continue
            query[param_name] = value
        if (
            name == 'body_fat'
            and cleaned.get('sex') == 'female'
            and 'hip_cm' not in query
        ):
            missing.append('hip_cm')
        return query, missing

    def parse_response(self, name, payload):
        values = {}
        for field_name in CALCULATORS[name].result_fields:
            value = payload.get(field_name)
            if value is None:
                continue
            if field_name in CATEGORICAL_FIELDS:
                values[field_name] = value
            elif (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
            ):
                values[field_name] = value
        return values

    def extract_error_detail(self, response):
        try:
            payload = response.json()
        except ValueError:
            return f'HTTP {response.status_code}'
        if isinstance(payload, dict):
            if payload.get('detail'):
                return str(payload['detail'])
            errors = payload.get('errors') or []
            if errors:
                details = []
                for error in errors:
                    parameter = error.get('parameter', '')
                    message = error.get('message', '')
                    details.append(f'{parameter}: {message}')
                return ', '.join(details)
            if payload.get('title'):
                return str(payload['title'])
        return f'HTTP {response.status_code}'

    def calculate(self, name, query, language='en'):
        url = API_BASE_URL + CALCULATORS[name].endpoint
        try:
            response = self.session.get(
                url, params=query, timeout=REQUEST_TIMEOUT
            )
        except requests.RequestException as error:
            raise CalculationError('network_error', str(error))
        if response.status_code == 429:
            raise CalculationError(
                'rate_limit_error', response.headers.get('Retry-After', '')
            )
        if response.status_code != 200:
            raise CalculationError(
                'api_error', self.extract_error_detail(response)
            )
        try:
            payload = response.json()
        except ValueError:
            raise CalculationError('api_error', 'Invalid JSON response')
        return CalculationResult(
            calculator=name,
            values=self.parse_response(name, payload),
            inputs=dict(query),
        )

    def calculate_all(self, raw_values, language='en'):
        cleaned, field_errors = self.clean_inputs(raw_values, language)
        report = CalculationReport(field_errors=field_errors)
        if field_errors:
            return report
        computed = {}
        for name in CALCULATORS:
            query, missing = self.build_query(name, cleaned, computed)
            if missing:
                report.skipped[name] = missing
                continue
            if self.request_delay:
                time.sleep(self.request_delay)
            try:
                result = self.calculate(name, query, language)
            except CalculationError as error:
                report.errors[name] = translate(
                    error.message_key, language, detail=error.detail
                )
                continue
            report.results.append(result)
            computed[name] = result.values
        return report
