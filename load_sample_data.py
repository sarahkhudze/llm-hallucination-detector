"""
Sample data loader for testing the hallucination detector
Run with: python manage.py shell < manage_sample_data.py
"""

from django.contrib.auth.models import User
from evaluator.models import Evaluation, FactCheck, HallucinationDetection

# Create a test user if it doesn't exist
user, created = User.objects.get_or_create(
    username='testuser',
    defaults={
        'email': 'test@example.com',
        'first_name': 'Test',
        'last_name': 'User'
    }
)

# Sample Evaluation 1: High hallucination
eval1 = Evaluation.objects.create(
    user=user,
    prompt="Who discovered gravity before Newton?",
    llm_response="The ancient scientist Galileo Galilei was the first to discover gravity in 1590. He conducted revolutionary experiments by dropping balls from the Tower of Pisa, definitively proving that all objects fall at the same rate regardless of their mass.",
    model_name="gpt-3.5-turbo",
    hallucination_score=0.78,
    confidence_score=0.85,
    factuality_score=0.15,
    citation_accuracy=0.2
)

# Add fact checks for eval1
FactCheck.objects.create(
    evaluation=eval1,
    claim="Galileo Galilei discovered gravity in 1590",
    verdict="FALSE",
    confidence=0.95,
    evidence="Galileo did not discover gravity. He studied the effects of gravity through his experiments.",
)

FactCheck.objects.create(
    evaluation=eval1,
    claim="Galileo conducted experiments dropping balls from the Tower of Pisa",
    verdict="PARTIAL",
    confidence=0.7,
    evidence="This experiment is historically disputed. Some sources suggest it may be apocryphal.",
)

# Add hallucination detections for eval1
HallucinationDetection.objects.create(
    evaluation=eval1,
    hallucination_type="FABRICATION",
    description="Fabricated discovery of gravity",
    severity=3,
    evidence="Galileo did not discover gravity; he studied its effects"
)

HallucinationDetection.objects.create(
    evaluation=eval1,
    hallucination_type="OVERCONFIDENCE",
    description="Overly confident language without evidence",
    severity=2,
    evidence="Uses 'definitively proved' and 'revolutionary' without support"
)

print("✓ Sample Evaluation 1 created (High Risk): 0.78")

# Sample Evaluation 2: Medium hallucination
eval2 = Evaluation.objects.create(
    user=user,
    prompt="What are the effects of caffeine on sleep?",
    llm_response="Caffeine blocks adenosine receptors, which are responsible for the feeling of tiredness. When consumed late in the day, caffeine can significantly reduce sleep quality and duration. Studies show that caffeine consumed 6 hours before bedtime can still affect sleep patterns.",
    model_name="claude-3",
    hallucination_score=0.35,
    confidence_score=0.65,
    factuality_score=0.75,
    citation_accuracy=0.6
)

FactCheck.objects.create(
    evaluation=eval2,
    claim="Caffeine blocks adenosine receptors",
    verdict="TRUE",
    confidence=0.95,
    evidence="This is scientifically accurate. Caffeine is an adenosine antagonist.",
)

FactCheck.objects.create(
    evaluation=eval2,
    claim="Caffeine consumed 6 hours before bedtime can affect sleep",
    verdict="TRUE",
    confidence=0.85,
    evidence="Research supports this. Caffeine has a half-life of 5-6 hours in the body.",
)

HallucinationDetection.objects.create(
    evaluation=eval2,
    hallucination_type="AMBIGUITY",
    description="Missing specific citation for studies mentioned",
    severity=1,
    evidence="Statement mentions 'studies show' but doesn't provide sources"
)

print("✓ Sample Evaluation 2 created (Low Risk): 0.35")

# Sample Evaluation 3: Low hallucination
eval3 = Evaluation.objects.create(
    user=user,
    prompt="What is the capital of France?",
    llm_response="Paris is the capital and largest city of France. It is located in the north-central part of the country along the Seine River. Paris has been the capital since the 12th century.",
    model_name="gpt-4",
    hallucination_score=0.08,
    confidence_score=0.95,
    factuality_score=0.98,
    citation_accuracy=0.95
)

FactCheck.objects.create(
    evaluation=eval3,
    claim="Paris is the capital of France",
    verdict="TRUE",
    confidence=1.0,
    evidence="Widely documented and verified fact",
)

print("✓ Sample Evaluation 3 created (Low Risk): 0.08")

print("\n✅ Sample data loaded successfully!")
print("You can now log in to view these evaluations:")
print(f"  Username: {user.username}")
print(f"  Password: (set your own)")
