import os
import django
import re

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallucination_detector.settings')
django.setup()

from evaluator.utils import HallucinationAnalyzer

analyzer = HallucinationAnalyzer()

test_claim = 'Paris is the capital of France'

# Test keyword extraction
keywords = analyzer._extract_keywords(test_claim)
print(f"Claim: {test_claim}")
print(f"Extracted keywords: {keywords}\n")

# Test Wikipedia search
import requests
try:
    for keyword in keywords[:2]:
        print(f"\nSearching Wikipedia for: '{keyword}'")
        url = f"https://en.wikipedia.org/w/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'srsearch': keyword,
            'list': 'search'
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()
        
        if data.get('query', {}).get('search'):
            search_results = data['query']['search']
            print(f"  Found {len(search_results)} results:")
            for i, result in enumerate(search_results[:3], 1):
                print(f"    {i}. {result.get('title')}")
                print(f"       Snippet: {result.get('snippet')[:100]}...")
        else:
            print("  No results found")
except Exception as e:
    print(f"Error: {e}")
