from django import forms
from .models import Ticket, Message


class TicketForm(forms.ModelForm):
    """Форма для создания тикета"""

    class Meta:
        model = Ticket
        fields = ['title', 'description', 'priority', 'category']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите тему обращения'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Опишите вашу проблему подробно...'
            }),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'title': 'Тема',
            'description': 'Описание',
            'priority': 'Приоритет',
            'category': 'Категория',
        }


class MessageForm(forms.ModelForm):
    """Форма для добавления сообщения"""

    class Meta:
        model = Message
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Напишите ваше сообщение...'
            }),
        }
        labels = {
            'content': 'Сообщение',
        }