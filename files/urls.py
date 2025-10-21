from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('folders/', views.folder_list, name='folder_list'),
    path('folders/add/', views.folder_add, name='folder_add'),
    path('folders/<int:folder_id>/delete/', views.folder_delete, name='folder_delete'),
    path('browse/<int:folder_id>/', views.browse_folder, name='browse_folder'),
    path('api/files/<int:folder_id>/', views.api_files, name='api_files'),
    path('api/search/', views.api_search, name='api_search'),  # Global search
    path('offline/', views.offline_view, name='offline'),
]
from django.views.generic import TemplateView
from django.urls import re_path

urlpatterns += [
    re_path(r'^sw\.js$', TemplateView.as_view(
        template_name='sw.js',
        content_type='application/javascript',
    ), name='sw.js'),
]
