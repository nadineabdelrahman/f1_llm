"""One-command live regression suite. Existing LLM responses and human ratings are never overwritten."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TESTS = [
    ('retrieval', 'evaluation.evaluate_retrieval', 'QA: 43/43 passed'),
    ('query_edges', 'evaluation.test_query_edges', 'Query edge cases: 5/5 passed'),
    ('session', 'ui.test_session', 'Session integration: 13/13 passed'),
    ('fallback', 'evaluation.test_fallback', 'Fallback regression: 4/4 groups passed'),
    ('plot', 'evaluation.test_plot_labels', 'SHAP display labels: passed'),
]


def main():
    results = []
    # Keep successful historical evidence if a live regression fails (e.g. credentials/network).
    qa_paths=[ROOT/'evaluation'/'qa_results.csv',ROOT/'evaluation'/'retrieval_evaluation_report.md']
    qa_backup={p:p.read_bytes() for p in qa_paths if p.exists()}
    for name, module, expected in TESTS:
        print('\n====', module, '====', flush=True)
        p = subprocess.run([sys.executable, '-m', module], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(p.stdout, end='', flush=True)
        ok = p.returncode == 0 and expected in p.stdout
        if name == 'retrieval' and not ok:
            for path, content in qa_backup.items():
                if path.exists():
                    path.with_name('failed_final_'+path.name).write_bytes(path.read_bytes())
                path.write_bytes(content)
            print('Previous successful QA evidence preserved; failed rerun saved separately.')
        results.append({'test': name, 'module': module, 'passed': ok, 'returncode': p.returncode, 'expected_summary': expected})
    (ROOT/'evaluation'/'final_regression_results.json').write_text(json.dumps(results, indent=2)+'\n')
    n = sum(r['passed'] for r in results)
    print(f'Final regression groups: {n}/{len(results)} passed')
    return 0 if n == len(results) else 1

if __name__ == '__main__':
    sys.exit(main())
