from django.urls import path
from . import views

app_name = 'evaluator'

urlpatterns = [
    path('', views.index, name='index'),
    path('evaluate/', views.evaluate, name='evaluate'),
    path('history/', views.history, name='history'),
    path('detail/<int:evaluation_id>/', views.detail, name='detail'),
    path('export/<int:evaluation_id>/', views.export_results, name='export'),
    path('statistics/', views.statistics, name='statistics'),
]