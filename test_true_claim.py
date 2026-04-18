import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallucination_detector.settings')
django.setup()

from evaluator.utils import HallucinationAnalyzer

analyzer = HallucinationAnalyzer()

# Test case: TRUE claim that should verify
test_response = 'Paris is the capital of France. France is located in Western Europe. The Eiffel Tower is in Paris.'

result = analyzer.analyze_response('What is the capital of France?', test_response)

print('\n=== TRUE CLAIMS TEST (WIKIPEDIA VERIFICATION) ===')
print(f'Response: {test_response}')
print(f'\nHallucination Score: {result["hallucination_score"]:.2f}')
print(f'Confidence Score: {result["confidence_score"]:.2f}')
print(f'Factuality Score: {result["factuality_score"]:.2f}')
print(f'\nExtracted Claims: {len(result["extracted_claims"])} claims')
for i, claim in enumerate(result["extracted_claims"], 1):
    print(f'  {i}. {claim}')

print(f'\n\nFact Checks ({len(result["fact_checks"])}):\n')
for fc in result["fact_checks"]:
    print(f'  Claim: {fc["claim"][:50]}...')
    print(f'    Verdict: {fc["verdict"]}')
    print(f'    Confidence: {fc["confidence"]}')
    print(f'    Evidence: {fc["evidence"][:80]}...')
    if fc.get('source_url'):
        print(f'    Source: {fc["source_url"]}')
    print()

print(f'\nDetected Hallucinations: {len(result["hallucinations"])}')
