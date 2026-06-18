from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, DetailView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from .models import Ticket, Message
from .forms import TicketForm, MessageForm


class TicketListView(LoginRequiredMixin, ListView):
    """Список тикетов"""
    model = Ticket
    template_name = 'tickets/ticket_list.html'
    context_object_name = 'tickets'
    paginate_by = 20

    def get_queryset(self):
        # Если пользователь сотрудник (is_staff) - видит все тикеты
        if self.request.user.is_staff:
            queryset = Ticket.objects.all().select_related('created_by', 'assigned_to', 'category')
        else:
            # Обычный пользователь видит только свои тикеты
            queryset = Ticket.objects.filter(created_by=self.request.user).select_related('assigned_to', 'category')

        # Фильтрация по статусу
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        # Фильтрация по приоритету
        priority = self.request.GET.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Статистика для дашборда
        if self.request.user.is_staff:
            queryset = Ticket.objects.all()
        else:
            queryset = Ticket.objects.filter(created_by=self.request.user)

        context['total_tickets'] = queryset.count()
        context['open_tickets'] = queryset.filter(status__in=['new', 'open', 'in_progress']).count()
        context['resolved_tickets'] = queryset.filter(status='resolved').count()
        context['closed_tickets'] = queryset.filter(status='closed').count()

        # Статус для фильтрации
        context['current_status'] = self.request.GET.get('status', '')
        context['current_priority'] = self.request.GET.get('priority', '')

        return context


class TicketCreateView(LoginRequiredMixin, CreateView):
    """Создание нового тикета"""
    model = Ticket
    form_class = TicketForm
    template_name = 'tickets/ticket_create.html'
    success_url = reverse_lazy('ticket_list')

    def form_valid(self, form):
        # Автоматически устанавливаем создателя
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Создание тикета'
        return context


class TicketDetailView(LoginRequiredMixin, DetailView):
    """Детальный просмотр тикета"""
    model = Ticket
    template_name = 'tickets/ticket_detail.html'
    context_object_name = 'ticket'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['message_form'] = MessageForm()

        # Получаем все сообщения
        messages_list = self.object.messages.select_related('author').all()
        context['messages'] = messages_list

        # Количество сообщений
        context['messages_count'] = messages_list.count()

        return context

    def dispatch(self, request, *args, **kwargs):
        # Проверка доступа: пользователь может видеть только свои тикеты или сотрудник
        ticket = self.get_object()
        if not (request.user.is_staff or ticket.created_by == request.user):
            messages.error(request, 'У вас нет доступа к этому тикету')
            return redirect('ticket_list')
        return super().dispatch(request, *args, **kwargs)


@login_required
def add_message(request, ticket_id):
    """Добавление сообщения в тикет"""
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Проверка прав
    if not (request.user.is_staff or ticket.created_by == request.user):
        messages.error(request, 'У вас нет доступа к этому тикету')
        return redirect('ticket_list')

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.ticket = ticket
            message.author = request.user
            message.save()

            # Обновляем статус тикета
            if not request.user.is_staff:
                # Если клиент пишет - меняем статус на "открыт"
                if ticket.status == 'closed' or ticket.status == 'resolved':
                    ticket.status = 'open'
            else:
                # Если сотрудник пишет - меняем статус на "в работе"
                if ticket.status == 'new':
                    ticket.status = 'open'
                elif ticket.status == 'open':
                    ticket.status = 'in_progress'

            ticket.save()
            messages.success(request, 'Сообщение добавлено')
        else:
            messages.error(request, 'Ошибка при добавлении сообщения')

    return redirect('ticket_detail', pk=ticket_id)


@login_required
def change_status(request, ticket_id, status):
    """Изменение статуса тикета (только для сотрудников)"""
    if not request.user.is_staff:
        messages.error(request, 'Только сотрудники могут изменять статус тикетов')
        return redirect('ticket_detail', pk=ticket_id)

    ticket = get_object_or_404(Ticket, id=ticket_id)

    allowed_statuses = ['new', 'open', 'in_progress', 'pending', 'resolved', 'closed']

    if status in allowed_statuses:
        ticket.status = status
        ticket.save()
        messages.success(request, f'Статус тикета изменен на "{ticket.get_status_display()}"')
    else:
        messages.error(request, 'Некорректный статус')

    return redirect('ticket_detail', pk=ticket_id)