from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import timedelta
import json
import csv

from .models import Evaluation, FactCheck, HallucinationDetection, EvaluationMetrics
from .forms import EvaluationForm, FactCheckForm
from .utils import HallucinationAnalyzer


def index(request):
    """Home page with evaluation form"""
    if request.method == 'POST':
        form = EvaluationForm(request.POST)
        if form.is_valid():
            evaluation = form.save(commit=False)
            evaluation.user = request.user if request.user.is_authenticated else None
            evaluation.save()
            
            # Analyze the response
            analyzer = HallucinationAnalyzer()
            analysis = analyzer.analyze_response(
                evaluation.prompt, 
                evaluation.llm_response, 
                evaluation.model_name
            )
            
            # Update scores
            evaluation.hallucination_score = analysis['hallucination_score']
            evaluation.confidence_score = analysis['confidence_score']
            evaluation.factuality_score = analysis['factuality_score']
            evaluation.citation_accuracy = analysis['citation_accuracy']
            evaluation.save()
            
            # Save fact checks
            for fc in analysis.get('fact_checks', []):
                FactCheck.objects.create(
                    evaluation=evaluation,
                    claim=fc.get('claim', ''),
                    verdict=fc.get('verdict', 'UNVERIFIABLE'),
                    confidence=fc.get('confidence', 0),
                    evidence=fc.get('evidence', ''),
                    source_url=fc.get('source_url', ''),
                )
            
            # Save hallucination detections
            for hall in analysis.get('hallucinations', []):
                HallucinationDetection.objects.create(
                    evaluation=evaluation,
                    hallucination_type=hall.get('type', 'FABRICATION'),
                    description=hall.get('description', ''),
                    severity=hall.get('severity', 1),
                    evidence=hall.get('evidence', ''),
                )
            
            return redirect('evaluator:detail', evaluation_id=evaluation.id)
    else:
        form = EvaluationForm()
    
    # Get recent evaluations
    recent_evaluations = Evaluation.objects.all()[:5]
    
    # Get statistics
    stats = {
        'total_evaluations': Evaluation.objects.count(),
        'average_hallucination': Evaluation.objects.aggregate(Avg('hallucination_score'))['hallucination_score__avg'] or 0,
        'high_risk': Evaluation.objects.filter(hallucination_score__gte=0.7).count(),
    }
    
    context = {
        'form': form,
        'recent_evaluations': recent_evaluations,
        'stats': stats,
    }
    return render(request, 'evaluator/index.html', context)


@csrf_exempt
def evaluate(request):
    """API endpoint for real-time evaluation"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            prompt = data.get('prompt', '')
            response = data.get('response', '')
            model_name = data.get('model_name', 'gpt-3.5-turbo')
            
            if not prompt or not response:
                return JsonResponse({'error': 'Missing prompt or response'}, status=400)
            
            # Save evaluation
            evaluation = Evaluation.objects.create(
                user=request.user if request.user.is_authenticated else None,
                prompt=prompt,
                llm_response=response,
                model_name=model_name,
            )
            
            # Analyze response
            analyzer = HallucinationAnalyzer()
            analysis = analyzer.analyze_response(prompt, response, model_name)
            
            # Update evaluation scores
            evaluation.hallucination_score = analysis['hallucination_score']
            evaluation.confidence_score = analysis['confidence_score']
            evaluation.factuality_score = analysis['factuality_score']
            evaluation.citation_accuracy = analysis['citation_accuracy']
            evaluation.save()
            
            # Save fact checks
            for fc in analysis.get('fact_checks', []):
                FactCheck.objects.create(
                    evaluation=evaluation,
                    claim=fc.get('claim', ''),
                    verdict=fc.get('verdict', 'UNVERIFIABLE'),
                    confidence=fc.get('confidence', 0),
                    evidence=fc.get('evidence', ''),
                    source_url=fc.get('source_url', ''),
                )
            
            # Save hallucination detections
            for hall in analysis.get('hallucinations', []):
                HallucinationDetection.objects.create(
                    evaluation=evaluation,
                    hallucination_type=hall.get('type', 'FABRICATION'),
                    description=hall.get('description', ''),
                    severity=hall.get('severity', 1),
                    evidence=hall.get('evidence', ''),
                )
            
            return JsonResponse({
                'id': evaluation.id,
                'hallucination_score': evaluation.hallucination_score,
                'hallucination_level': evaluation.hallucination_level,
                'confidence_score': evaluation.confidence_score,
                'factuality_score': evaluation.factuality_score,
                'citation_accuracy': evaluation.citation_accuracy,
                'fact_checks': analysis.get('fact_checks', []),
                'hallucinations': analysis.get('hallucinations', []),
            })
        
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def detail(request, evaluation_id):
    """Detailed view of a single evaluation"""
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    fact_checks = evaluation.fact_checks.all()
    hallucinations = evaluation.hallucinations.all()
    
    context = {
        'evaluation': evaluation,
        'fact_checks': fact_checks,
        'hallucinations': hallucinations,
    }
    return render(request, 'evaluator/results.html', context)


def history(request):
    """View all evaluations"""
    # Filter options
    filter_level = request.GET.get('level')
    search = request.GET.get('search')
    
    evaluations = Evaluation.objects.all()
    
    if filter_level:
        if filter_level == 'high':
            evaluations = evaluations.filter(hallucination_score__gte=0.7)
        elif filter_level == 'medium':
            evaluations = evaluations.filter(hallucination_score__gte=0.4, hallucination_score__lt=0.7)
        elif filter_level == 'low':
            evaluations = evaluations.filter(hallucination_score__lt=0.4)
    
    if search:
        evaluations = evaluations.filter(
            Q(prompt__icontains=search) | 
            Q(llm_response__icontains=search)
        )
    
    # Pagination
    page_num = request.GET.get('page', 1)
    from django.core.paginator import Paginator
    paginator = Paginator(evaluations, 20)
    page = paginator.get_page(page_num)
    
    context = {
        'page': page,
        'filter_level': filter_level,
        'search': search,
    }
    return render(request, 'evaluator/history.html', context)


def statistics(request):
    """Dashboard with statistics"""
    # Overall stats
    total_evaluations = Evaluation.objects.count()
    avg_hallucination = Evaluation.objects.aggregate(Avg('hallucination_score'))['hallucination_score__avg'] or 0
    
    # Risk distribution
    high_risk = Evaluation.objects.filter(hallucination_score__gte=0.7).count()
    medium_risk = Evaluation.objects.filter(hallucination_score__gte=0.4, hallucination_score__lt=0.7).count()
    low_risk = Evaluation.objects.filter(hallucination_score__lt=0.4).count()
    
    # Hallucination types
    hallucination_types = HallucinationDetection.objects.values('hallucination_type').annotate(count=Count('id'))
    
    # Top models
    top_models = Evaluation.objects.values('model_name').annotate(
        count=Count('id'),
        avg_score=Avg('hallucination_score')
    ).order_by('-count')[:5]
    
    # Last 7 days trend
    seven_days_ago = timezone.now() - timedelta(days=7)
    daily_data = Evaluation.objects.filter(created_at__gte=seven_days_ago).extra(
        select={'date': 'DATE(created_at)'}
    ).values('date').annotate(count=Count('id'), avg_score=Avg('hallucination_score')).order_by('date')
    
    context = {
        'total_evaluations': total_evaluations,
        'avg_hallucination': round(avg_hallucination, 2),
        'high_risk': high_risk,
        'medium_risk': medium_risk,
        'low_risk': low_risk,
        'hallucination_types': list(hallucination_types),
        'top_models': list(top_models),
        'daily_data': list(daily_data),
    }
    return render(request, 'evaluator/statistics.html', context)


def export_results(request, evaluation_id):
    """Export evaluation results as CSV"""
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="evaluation_{evaluation_id}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Evaluation Results', f'ID: {evaluation.id}'])
    writer.writerow(['Created', evaluation.created_at])
    writer.writerow([])
    
    writer.writerow(['Prompt'])
    writer.writerow([evaluation.prompt])
    writer.writerow([])
    
    writer.writerow(['LLM Response'])
    writer.writerow([evaluation.llm_response])
    writer.writerow([])
    
    writer.writerow(['Scores'])
    writer.writerow(['Hallucination Score', evaluation.hallucination_score])
    writer.writerow(['Confidence Score', evaluation.confidence_score])
    writer.writerow(['Factuality Score', evaluation.factuality_score])
    writer.writerow(['Citation Accuracy', evaluation.citation_accuracy])
    writer.writerow([])
    
    writer.writerow(['Fact Checks'])
    writer.writerow(['Claim', 'Verdict', 'Confidence', 'Evidence'])
    for fc in evaluation.fact_checks.all():
        writer.writerow([fc.claim, fc.verdict, fc.confidence, fc.evidence])
    writer.writerow([])
    
    writer.writerow(['Detected Hallucinations'])
    writer.writerow(['Type', 'Severity', 'Description', 'Evidence'])
    for hall in evaluation.hallucinations.all():
        writer.writerow([hall.hallucination_type, hall.severity, hall.description, hall.evidence])
    
    return response
