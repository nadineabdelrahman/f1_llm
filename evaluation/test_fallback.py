"""Credential-safe fallback regression tests (no external API calls)."""
from unittest.mock import patch
from llm.service import MODELS, REFUSAL, generate, qa_context, prediction_context


def main():
    context = qa_context(
        'How many wins did Lewis Hamilton have in 2020?',
        'driver_season_performance',
        {'driver': {'status': 'ok', 'driverId': 1, 'driver': 'Lewis Hamilton'}, 'year': 2020},
        {'status': 'ok', 'template': 'driver_season_performance',
         'parameters': {'driverId': 1, 'year': 2020},
         'results': [{'Driver': 'Lewis Hamilton', 'Wins': 11}]},
    )
    with patch('llm.service.key', return_value=''):
        for model in MODELS:
            r = generate(context, model)
            assert r['status'] == 'api_error' and r['error'] == 'API connection error'
            assert 'Lewis Hamilton' in r['answer'] and 'Wins: 11' in r['answer']
        print('PASS missing-key fallback for all 3 models')
    with patch('llm.service.key', return_value='test-placeholder'), \
         patch('llm.service.Groq', side_effect=RuntimeError('simulated private diagnostic')):
        for model in MODELS:
            r = generate(context, model)
            assert r['status'] == 'api_error' and r['error'] == 'API connection error'
            assert 'simulated private diagnostic' not in r['answer'] and 'Wins: 11' in r['answer']
        print('PASS connection-failure fallback for all 3 models')
    with patch('llm.service.key', side_effect=AssertionError('Should not call API for refusal')):
        r = generate({'status': 'no_results'}, MODELS[0])
        assert r['status'] == 'deterministic' and r['answer'] == REFUSAL
        print('PASS deterministic no-results refusal')
    source = {'prediction': {'probability': 0.4, 'threshold': 0.3963, 'prediction': 'Podium',
                              'predicted_class': 1, 'features': {'grid': 2}, 'actual_podium': 1},
              'explanation': {'base_probability': 0.25, 'positive_features': [
                  {'feature': 'grid', 'percentage_points': 5}], 'negative_features': [], 'global_importance': []},
              'pre_race_context': {}, 'actual_finish': 1}
    c = prediction_context(source)
    assert 'actual_finish' not in c and 'actual_podium' not in c['prediction']
    with patch('llm.service.key', return_value=''):
        r = generate(c, MODELS[0])
        assert r['status'] == 'api_error' and '40.00%' in r['answer'] and 'grid' in r['answer']
        print('PASS prediction fallback and outcome exclusion')
    print('Fallback regression: 4/4 groups passed')

if __name__ == '__main__':
    main()
