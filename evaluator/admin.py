from django.contrib import admin
from .models import Evaluation, FactCheck, HallucinationDetection, EvaluationMetrics


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ('id', 'prompt_short', 'model_name', 'hallucination_score', 
                   'hallucination_level', 'created_at')
    list_filter = ('model_name', 'created_at', 'hallucination_score')
    search_fields = ('prompt', 'llm_response')
    readonly_fields = ('created_at', 'updated_at')
    
    def prompt_short(self, obj):
        return obj.prompt[:50] + "..." if len(obj.prompt) > 50 else obj.prompt
    prompt_short.short_description = 'Prompt'


@admin.register(FactCheck)
class FactCheckAdmin(admin.ModelAdmin):
    list_display = ('claim_short', 'verdict', 'confidence', 'evaluation')
    list_filter = ('verdict', 'created_at')
    search_fields = ('claim', 'evidence')
    
    def claim_short(self, obj):
        return obj.claim[:50] + "..." if len(obj.claim) > 50 else obj.claim
    claim_short.short_description = 'Claim'


@admin.register(HallucinationDetection)
class HallucinationDetectionAdmin(admin.ModelAdmin):
    list_display = ('hallucination_type', 'severity', 'evaluation', 'created_at')
    list_filter = ('hallucination_type', 'severity', 'created_at')
    search_fields = ('description', 'evidence')


@admin.register(EvaluationMetrics)
class EvaluationMetricsAdmin(admin.ModelAdmin):
    list_display = ('date', 'total_evaluations', 'average_hallucination_score',
                   'high_risk_count', 'medium_risk_count', 'low_risk_count')
    list_filter = ('date',)

