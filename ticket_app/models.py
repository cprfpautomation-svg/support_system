import uuid
from django.db import models


class Ticket(models.Model):

    REQUEST_TYPES = [
        ('DIAGNOSTIC', 'Diagnostic Assistance'),
        ('PARTS', 'Parts Request'),
        ('BOARD_REPAIR', 'Board Repair'),
    ]

    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('AWAITING_INFO', 'Awaiting Information'),
        ('RESOLVED', 'Resolved'),
    ]

    ticket_number = models.CharField(max_length=20, unique=True, editable=False)

    company_name = models.CharField(max_length=150)
    contact_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)

    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES)

    appliance_type = models.CharField(max_length=100, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    model_number = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)

    part_number = models.CharField(max_length=100, blank=True)

    subject = models.CharField(max_length=200)
    description = models.TextField()
    troubleshooting_done = models.TextField(blank=True)

    board_shipping = models.BooleanField(default=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN', db_index=True)

    access_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['request_type', 'created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.ticket_number


class TicketMessage(models.Model):

    SENDER_CHOICES = [
        ('COMPANY', 'Company'),
        ('TEAM', 'Support Team'),
    ]

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='messages'
    )

    sender = models.CharField(max_length=10, choices=SENDER_CHOICES)
    message = models.TextField()
    is_internal = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.sender}"


class TicketAttachment(models.Model):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='attachments'
    )
    file = models.FileField(upload_to='ticket_attachments/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.file.name}"