from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Prefetch
from .models import Ticket, TicketMessage
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.core.files.base import ContentFile
import os
from .models import Ticket, TicketMessage, TicketAttachment

@staff_member_required(login_url='/admin/login/')
def ticket_dashboard(request):
    tickets = Ticket.objects.all()

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')
    request_type = request.GET.get('type', '')

    if search:
        tickets = tickets.filter(
            Q(ticket_number__icontains=search) |
            Q(company_name__icontains=search) |
            Q(subject__icontains=search)
        )

    if status in dict(Ticket.STATUS_CHOICES):
        tickets = tickets.filter(status=status)

    if request_type in dict(Ticket.REQUEST_TYPES):
        tickets = tickets.filter(request_type=request_type)

    summary = Ticket.objects.aggregate(
        total=Count('id'),
        open=Count('id', filter=Q(status='OPEN')),
        in_progress=Count('id', filter=Q(status='IN_PROGRESS')),
        awaiting=Count('id', filter=Q(status='AWAITING_INFO')),
        resolved=Count('id', filter=Q(status='RESOLVED')),
    )

    paginator = Paginator(tickets, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'ticket_app/dashboard.html', {
        'page_obj': page_obj,
        'summary': summary,
        'search': search,
        'selected_status': status,
        'selected_type': request_type,
        'status_choices': Ticket.STATUS_CHOICES,
        'request_types': Ticket.REQUEST_TYPES,
    })


@require_http_methods(["GET", "POST"])
def view_ticket(request, token):

    ticket = get_object_or_404(
        Ticket.objects.prefetch_related(
            Prefetch(
                'messages',
                queryset=TicketMessage.objects.filter(
                    is_internal=False
                ).order_by('created_at')
            )
        ),
        access_token=token
    )

    if request.method == "POST":
        message = request.POST.get('message', '').strip()

        if not message:
            return JsonResponse({
                'success': False,
                'error': 'Message cannot be empty.'
            }, status=400)

        if ticket.status == 'RESOLVED':
            return JsonResponse({
                'success': False,
                'error': 'This ticket has been resolved.'
            }, status=400)

        TicketMessage.objects.create(
            ticket=ticket,
            sender='COMPANY',
            message=message
        )

        return JsonResponse({'success': True})

    return render(request, 'ticket_app/view_ticket.html', {
        'ticket': ticket,
        'messages': ticket.messages.all()
    })


@require_http_methods(["GET", "POST"])
def submit_ticket(request):
    if request.method == "POST":
        files = request.FILES.getlist('attachments')

        allowed_extensions = {
            '.jpg', '.jpeg', '.png', '.webp',
            '.pdf', '.mp4', '.mov'
        }

        if len(files) > 5:
            return JsonResponse({
                'success': False,
                'error': 'You can upload a maximum of 5 files.'
            }, status=400)

        for file in files:
            extension = os.path.splitext(file.name)[1].lower()

            if extension not in allowed_extensions:
                return JsonResponse({
                    'success': False,
                    'error': f'{file.name} has an unsupported file type.'
                }, status=400)

            if file.size > 10 * 1024 * 1024:
                return JsonResponse({
                    'success': False,
                    'error': f'{file.name} exceeds the 10 MB limit.'
                }, status=400)

        data = request.POST

        ticket = Ticket.objects.create(
            company_name=data.get('company_name', '').strip(),
            contact_name=data.get('contact_name', '').strip(),
            email=data.get('email', '').strip(),
            phone=data.get('phone', '').strip(),
            request_type=data.get('request_type'),
            appliance_type=data.get('appliance_type', '').strip(),
            brand=data.get('brand', '').strip(),
            model_number=data.get('model_number', '').strip(),
            serial_number=data.get('serial_number', '').strip(),
            part_number=data.get('part_number', '').strip() or data.get('part_number_board', '').strip(),
            subject=data.get('subject', '').strip(),
            description=data.get('description', '').strip(),
            troubleshooting_done=data.get('troubleshooting_done', '').strip(),
            board_shipping=data.get('board_shipping') == 'yes',
        )

        for file in files:
            TicketAttachment.objects.create(
                ticket=ticket,
                file=file
            )

        return JsonResponse({
            'success': True,
            'ticket_number': ticket.ticket_number,
            'ticket_url': f'/ticket/{ticket.access_token}/'
        })

    return render(request, 'ticket_app/submit_ticket.html')

@staff_member_required(login_url='/admin/login/')
def staff_ticket_detail(request, ticket_id):
    ticket = get_object_or_404(
        Ticket.objects.prefetch_related('messages'),
        id=ticket_id
    )

    return render(request, 'ticket_app/staff_ticket_detail.html', {
        'ticket': ticket,
        'messages': ticket.messages.all(),
        'status_choices': Ticket.STATUS_CHOICES,
    })


@require_POST
@staff_member_required(login_url='/admin/login/')
def staff_ticket_action(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    action = request.POST.get('action')

    if action == 'status':
        status = request.POST.get('status')

        if status not in dict(Ticket.STATUS_CHOICES):
            return JsonResponse({
                'success': False,
                'error': 'Invalid status.'
            }, status=400)

        ticket.status = status
        ticket.save(update_fields=['status', 'updated_at'])

        return JsonResponse({
            'success': True,
            'status': ticket.get_status_display(),
            'status_value': ticket.status,
        })

    if action == 'message':
        message = request.POST.get('message', '').strip()
        internal = request.POST.get('internal') == 'true'

        if not message:
            return JsonResponse({
                'success': False,
                'error': 'Message cannot be empty.'
            }, status=400)

        if ticket.status == 'RESOLVED' and not internal:
            return JsonResponse({
                'success': False,
                'error': 'Reopen the ticket before sending a reply.'
            }, status=400)

        ticket_message = TicketMessage.objects.create(
            ticket=ticket,
            sender='TEAM',
            message=message,
            is_internal=internal,
        )

        return JsonResponse({
            'success': True,
            'message': ticket_message.message,
            'internal': ticket_message.is_internal,
            'sender': 'Internal Note' if internal else 'Support Team',
            'created_at': ticket_message.created_at.strftime('%b %d, %Y %H:%M'),
        })

    return JsonResponse({
        'success': False,
        'error': 'Invalid action.'
    }, status=400)