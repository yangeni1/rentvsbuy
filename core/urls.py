from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.index, name='index'),
    path('result/<int:pk>/', views.result, name='result'),
    path('result/<int:pk>/export.csv', views.calculation_export, name='calculation_export'),
    path('history/', views.history, name='history'),
    path('compare/', views.compare, name='compare'),
    path('api/calculations/', views.calculation_api_list, name='calculation_api_list'),
    path('api/calculations/<int:pk>/', views.calculation_api_detail, name='calculation_api_detail'),
    path('about/', views.about, name='about'),
]
