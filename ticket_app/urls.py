from django.urls import path
from . import views

urlpatterns = [
    path('', views.submit_ticket, name='submit_ticket'),
    path('ticket/<uuid:token>/', views.view_ticket, name='view_ticket'),

    path('staff/', views.ticket_dashboard, name='ticket_dashboard'),
    path('staff/ticket/<int:ticket_id>/', views.staff_ticket_detail, name='staff_ticket_detail'),
    path('staff/ticket/<int:ticket_id>/action/', views.staff_ticket_action, name='staff_ticket_action'),
]