from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Главная страница (список тикетов)
    path('', views.TicketListView.as_view(), name='ticket_list'),

    # Создание тикета
    path('ticket/new/', views.TicketCreateView.as_view(), name='ticket_create'),

    # Просмотр тикета
    path('ticket/<int:pk>/', views.TicketDetailView.as_view(), name='ticket_detail'),

    # Добавление сообщения
    path('ticket/<int:ticket_id>/message/', views.add_message, name='add_message'),

    # Изменение статуса тикета
    path('ticket/<int:ticket_id>/status/<str:status>/', views.change_status, name='change_status'),
]