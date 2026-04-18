#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallucination_detector.settings')
django.setup()

from evaluator.utils import HallucinationAnalyzer

analyzer = HallucinationAnalyzer()

# Test case 1: Obviously false claims
test_response = 'London is the capital of France. absolutely. France is in South Africa. France has 50 states.'

result = analyzer.analyze_response('What is the capital of France?', test_response)

print('\n=== TEST 1: OBVIOUS FALSE CLAIMS ===')
print(f'Response: {test_response}')
print(f'\nHallucination Score: {result["hallucination_score"]:.2f}')
print(f'Confidence Score: {result["confidence_score"]:.2f}')
print(f'Factuality Score: {result["factuality_score"]:.2f}')
print(f'Citation Accuracy: {result["citation_accuracy"]:.2f}')
print(f'\nExtracted Claims: {len(result["extracted_claims"])} claims')
for i, claim in enumerate(result["extracted_claims"][:3], 1):
    print(f'  {i}. {claim[:60]}...')
print(f'\nDetected Hallucinations ({len(result["hallucinations"])}):', [h["description"][:50] for h in result["hallucinations"]])
print(f'\nFact Checks ({len(result["fact_checks"])}):', [(fc["claim"][:30], fc["verdict"]) for fc in result["fact_checks"]])

# Test case 2: True claim
test_response2 = 'Paris is the capital of France. France is located in Western Europe.'
result2 = analyzer.analyze_response('What is the capital of France?', test_response2)

print('\n\n=== TEST 2: TRUE CLAIMS ===')
print(f'Response: {test_response2}')
print(f'\nHallucination Score: {result2["hallucination_score"]:.2f}')
print(f'Confidence Score: {result2["confidence_score"]:.2f}')
print(f'Factuality Score: {result2["factuality_score"]:.2f}')
print(f'Detected Hallucinations: {len(result2["hallucinations"])}')

# Test case 3: Mixed with confidence
test_response3 = 'London is absolutely and without doubt the capital of France. Edison invented electricity. This is definitely true.'
result3 = analyzer.analyze_response('What is the capital of France?', test_response3)

print('\n\n=== TEST 3: FALSE CLAIMS WITH HIGH CONFIDENCE ===')
print(f'Response: {test_response3}')
print(f'\nHallucination Score: {result3["hallucination_score"]:.2f}')
print(f'Confidence Score: {result3["confidence_score"]:.2f}')
print(f'Factuality Score: {result3["factuality_score"]:.2f}')
print(f'Detected Hallucinations: {len(result3["hallucinations"])}')
print(f'Hallucinations: {[h["description"][:40] for h in result3["hallucinations"]]}')
