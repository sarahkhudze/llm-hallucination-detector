import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallucination_detector.settings')
django.setup()

from evaluator.models import Evaluation

evals = Evaluation.objects.all().order_by('-created_at')[:5]
print("\n=== RECENT EVALUATIONS ===\n")
for e in evals:
    print(f"ID: {e.id}")
    print(f"  Prompt: {e.prompt[:60]}...")
    print(f"  Response: {e.llm_response[:60]}...")
    print(f"  Score: {e.hallucination_score:.2f}")
    print(f"  Level: {e.hallucination_level}")
    print(f"  Created: {e.created_at}")
    print()
