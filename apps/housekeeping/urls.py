from django.urls import path

from . import views

app_name = 'housekeeping'

urlpatterns = [
    path('', views.board, name='board'),
    path('tasks/<int:task_id>/done/', views.mark_task_done, name='mark_task_done'),
    path('rooms/<int:room_id>/report-issue/', views.report_issue, name='report_issue'),
    path('tickets/<int:ticket_id>/resolve/', views.resolve_ticket, name='resolve_ticket'),
]
