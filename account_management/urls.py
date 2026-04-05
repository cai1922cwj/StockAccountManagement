from django.urls import path
from . import views

import os
urlpatterns = [
    path('', views.index, name='index'),
    path('holders/', views.holder_list, name='holder_list'),
    path('holders/<int:pk>/', views.holder_detail, name='holder_detail'),
    path('holders/create/', views.holder_create, name='holder_create'),
    path('holders/<int:pk>/edit/', views.holder_edit, name='holder_edit'),
    path('holders/<int:pk>/delete/', views.holder_delete, name='holder_delete'),
    path('import/', views.import_data, name='import_data'),
    path('export/word/', views.export_to_word, name='export_to_word'),
    path('chart/<str:chart_type>/', views.generate_chart, name='generate_chart'),
    path('background/', views.background_setting, name='background_setting'),
    path('news/', views.company_news, name='company_news'),
    # 企业新闻URL
    path('news/', views.company_news, name='company_news'),
    path('news/<int:pk>/edit/', views.edit_news, name='edit_news'),
    path('news/<int:pk>/delete/', views.delete_news, name='delete_news'),
    # 股票行情URL
    path('stock/', views.stock_quotes, name='stock_quotes'),
    path('stock/get-data/', views.get_stock_data, name='get_stock_data'),
    # 个股概况URL
    path('stock-info/<str:info_type>/<str:stock_code>/', views.stock_info, name='stock_info'),
]
