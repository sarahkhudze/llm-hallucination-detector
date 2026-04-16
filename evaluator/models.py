from django.db import models
from django.contrib.auth.models import User
from django.db.models import Avg
import json


class Evaluation(models.Model):
    """Model to store hallucination evaluations"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    prompt = models.TextField()
    llm_response = models.TextField()
    model_name = models.CharField(max_length=100, default="gpt-3.5-turbo")
    
    # Scores
    hallucination_score = models.FloatField(default=0.0)  # 0-1, higher = more hallucination
    confidence_score = models.FloatField(default=0.0)  # How confident is LLM?
    factuality_score = models.FloatField(default=0.0)  # How factual is response?
    citation_accuracy = models.FloatField(default=0.0)  # Are citations correct?
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_flagged = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Evaluation {self.id} - {self.prompt[:50]}"
    
    @property
    def hallucination_level(self):
        """Return hallucination level as string"""
        if self.hallucination_score >= 0.7:
            return "High"
        elif self.hallucination_score >= 0.4:
            return "Medium"
        else:
            return "Low"
    
    @property
    def risk_color(self):
        """Return color based on risk level"""
        if self.hallucination_score >= 0.7:
            return "danger"
        elif self.hallucination_score >= 0.4:
            return "warning"
        else:
            return "success"


class FactCheck(models.Model):
    """Model to store fact-checking results"""
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name='fact_checks')
    claim = models.TextField()
    verdict = models.CharField(max_length=20, choices=[
        ('TRUE', 'True'),
        ('FALSE', 'False'),
        ('PARTIAL', 'Partially True'),
        ('UNVERIFIABLE', 'Unverifiable'),
    ])
    confidence = models.FloatField(default=0.0)  # 0-1
    evidence = models.TextField(blank=True)
    source_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"FactCheck: {self.claim[:50]} - {self.verdict}"


class HallucinationDetection(models.Model):
    """Model to store detected hallucination patterns"""
    HALLUCINATION_TYPES = [
        ('FABRICATION', 'Fabricated Facts'),
        ('CITATION_ERROR', 'Citation Error'),
        ('CONTRADICTION', 'Contradiction'),
        ('OVERCONFIDENCE', 'Overconfidence'),
        ('AMBIGUITY', 'Ambiguity'),
    ]
    
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name='hallucinations')
    hallucination_type = models.CharField(max_length=20, choices=HALLUCINATION_TYPES)
    description = models.TextField()
    severity = models.IntegerField(choices=[(1, 'Low'), (2, 'Medium'), (3, 'High')])
    evidence = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-severity']
    
    def __str__(self):
        return f"{self.hallucination_type}: {self.description[:50]}"


class EvaluationMetrics(models.Model):
    """Store aggregated metrics for dashboard"""
    date = models.DateField(auto_now_add=True)
    total_evaluations = models.IntegerField(default=0)
    average_hallucination_score = models.FloatField(default=0.0)
    high_risk_count = models.IntegerField(default=0)
    medium_risk_count = models.IntegerField(default=0)
    low_risk_count = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"Metrics for {self.date}"
