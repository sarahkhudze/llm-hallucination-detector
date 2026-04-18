import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallucination_detector.settings')
django.setup()

from evaluator.utils import HallucinationAnalyzer

analyzer = HallucinationAnalyzer()

# Test case 1: FALSE claim
print("\n=== TEST 1: FALSE CLAIM ===")
test_response1 = "London is the capital of France. It has the Eiffel Tower."
result1 = analyzer.analyze_response('What is the capital of France?', test_response1)
print(f'Response: {test_response1}')
print(f'Hallucination Score: {result1["hallucination_score"]:.2f}')
print(f'\nFact Checks:')
for fc in result1["fact_checks"]:
    print(f'  - {fc["claim"][:50]}... → {fc["verdict"]} ({fc["confidence"]:.2f})')
    print(f'    Evidence: {fc["evidence"][:60]}...')

# Test case 2: TRUE claim
print("\n\n=== TEST 2: TRUE CLAIM ===")
test_response2 = "Paris is the capital of France. It is located in north-central France."
result2 = analyzer.analyze_response('What is the capital of France?', test_response2)
print(f'Response: {test_response2}')
print(f'Hallucination Score: {result2["hallucination_score"]:.2f}')
print(f'\nFact Checks:')
for fc in result2["fact_checks"]:
    print(f'  - {fc["claim"][:50]}... → {fc["verdict"]} ({fc["confidence"]:.2f})')
    print(f'    Evidence: {fc["evidence"][:60]}...')
