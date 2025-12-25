from django.urls import path
from . import views

urlpatterns = [
    path('', views.task_list, name='task_list'),
    path('create/', views.task_create, name='task_create'),
    path('edit/<int:id>/', views.task_edit, name='task_edit'),
    path('delete/<int:id>/', views.task_delete, name='task_delete'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.register, name='register'),
    path('export_excel/', views.export_excel, name='export_excel'),
    path('export_pdf/', views.export_pdf, name='export_pdf'),
    path('task/<int:id>/export_excel/', views.export_task_excel, name='task_export_excel'),
    path('task/<int:id>/export_pdf/', views.export_task_pdf, name='task_export_pdf'),

    # Import endpoints
    path('import_excel/', views.import_excel, name='import_excel'),
    path('import_pdf/', views.import_pdf, name='import_pdf'),
]
