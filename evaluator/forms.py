from django import forms
from .models import Evaluation


class EvaluationForm(forms.ModelForm):
    """Form for user to input prompt and LLM response"""
    
    class Meta:
        model = Evaluation
        fields = ['prompt', 'llm_response', 'model_name']
        widgets = {
            'prompt': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your prompt/question (e.g., "Who discovered gravity before Newton?")',
                'rows': 4,
            }),
            'llm_response': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Paste the LLM response to evaluate',
                'rows': 6,
            }),
            'model_name': forms.Select(attrs={
                'class': 'form-select',
            }),
        }
    
    model_name = forms.ChoiceField(
        choices=[
            ('gpt-3.5-turbo', 'GPT-3.5 Turbo'),
            ('gpt-4', 'GPT-4'),
            ('claude-3', 'Claude 3'),
            ('llama-2', 'Llama 2'),
            ('gemini', 'Google Gemini'),
            ('other', 'Other'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class FactCheckForm(forms.Form):
    """Form for manual fact-checking"""
    claim = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter a claim to fact-check',
            'rows': 3,
        })
    )
    verdict = forms.ChoiceField(
        choices=[
            ('TRUE', 'True'),
            ('FALSE', 'False'),
            ('PARTIAL', 'Partially True'),
            ('UNVERIFIABLE', 'Unverifiable'),
        ],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    evidence = forms.CharField(
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Evidence for your verdict',
            'rows': 3,
        })
    )
