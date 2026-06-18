from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator
import os


class Department(models.Model):
    """Отделы компании"""
    name = models.CharField(max_length=100, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Отдел'
        verbose_name_plural = 'Отделы'


class Category(models.Model):
    """Категории тикетов"""
    name = models.CharField(max_length=100, verbose_name='Название')
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='categories', null=True,
                                   blank=True)
    description = models.TextField(blank=True, verbose_name='Описание')
    sla_hours = models.IntegerField(default=24, verbose_name='SLA в часах')  # Срок реакции

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'


class Ticket(models.Model):
    """Тикет (заявка)"""

    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('open', 'Открыт'),
        ('in_progress', 'В работе'),
        ('pending', 'Ожидает ответа'),
        ('resolved', 'Решен'),
        ('closed', 'Закрыт'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Низкий'),
        ('medium', 'Средний'),
        ('high', 'Высокий'),
        ('critical', 'Критический'),
    ]

    # Основная информация
    title = models.CharField(max_length=200, verbose_name='Тема', db_index=True)
    description = models.TextField(verbose_name='Описание')

    # Статусы и приоритеты
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', db_index=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', db_index=True)

    # Связи с пользователями
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_tickets',
        verbose_name='Создал'
    )
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets',
        verbose_name='Назначен'
    )

    # Категории и отделы
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets',
        verbose_name='Категория'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets',
        verbose_name='Отдел'
    )

    # Временные метки
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    # SLA
    sla_deadline = models.DateTimeField(null=True, blank=True, verbose_name='Срок выполнения')

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['assigned_to', 'status']),
        ]

    def __str__(self):
        return f"#{self.id} - {self.title}"

    def save(self, *args, **kwargs):
        # Устанавливаем SLA при создании
        if not self.pk and self.category and self.category.sla_hours:
            self.sla_deadline = timezone.now() + timezone.timedelta(hours=self.category.sla_hours)

        # Устанавливаем время решения
        if self.status == 'resolved' and not self.resolved_at:
            self.resolved_at = timezone.now()

        super().save(*args, **kwargs)


class Message(models.Model):
    """Сообщения в тикете"""

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Тикет'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Автор'
    )
    content = models.TextField(verbose_name='Сообщение')
    is_internal = models.BooleanField(default=False, verbose_name='Внутренний комментарий')

    # Вложения
    attachment = models.FileField(
        upload_to='attachments/%Y/%m/%d/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'pdf', 'doc', 'docx', 'txt'])],
        verbose_name='Вложение'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Сообщение #{self.id} к тикету #{self.ticket.id}"


class TicketHistory(models.Model):
    """История изменений тикета"""

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='history')
    changed_by = models.ForeignKey(User, on_delete=models.CASCADE)
    changed_at = models.DateTimeField(auto_now_add=True)

    field_name = models.CharField(max_length=50, verbose_name='Поле')
    old_value = models.TextField(blank=True, verbose_name='Старое значение')
    new_value = models.TextField(blank=True, verbose_name='Новое значение')

    class Meta:
        ordering = ['-changed_at']
        verbose_name = 'История изменений'
        verbose_name_plural = 'Истории изменений'

    def __str__(self):
        return f"Изменение тикета #{self.ticket.id} в {self.changed_at}"


class Attachment(models.Model):
    """Отдельная модель для вложений"""

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='attachments',
        null=True,
        blank=True
    )
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='attachments',
        null=True,
        blank=True
    )
    file = models.FileField(
        upload_to='attachments/%Y/%m/%d/',
        verbose_name='Файл'
    )
    filename = models.CharField(max_length=255, verbose_name='Имя файла')
    file_size = models.IntegerField(verbose_name='Размер файла (байт)')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


class Notification(models.Model):
    """Уведомления пользователей"""

    NOTIFICATION_TYPES = [
        ('ticket_created', 'Создан тикет'),
        ('ticket_assigned', 'Назначен тикет'),
        ('ticket_resolved', 'Тикет решен'),
        ('new_message', 'Новое сообщение'),
        ('sla_warning', 'Предупреждение SLA'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Уведомление для {self.user.username}: {self.title}"