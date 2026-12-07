from django.contrib import admin
from .models import Ticket, TicketMessage


class TicketMessageInline(admin.TabularInline):
    model = TicketMessage
    extra = 1
    fields = ('sender', 'message', 'is_internal', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        'ticket_number',
        'company_name',
        'contact_name',
        'request_type',
        'status',
        'created_at',
    )

    list_filter = ('request_type', 'status', 'created_at')

    search_fields = (
        'ticket_number',
        'company_name',
        'contact_name',
        'email',
        'phone',
        'subject',
    )

    readonly_fields = (
        'ticket_number',
        'access_token',
        'created_at',
        'updated_at',
    )

    inlines = [TicketMessageInline]
    ordering = ('-created_at',)