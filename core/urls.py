from django.urls import path

from .views import accounts, admin, organizer, public, reports

urlpatterns = [
    # Anyone
    path('', public.home, name='home'),
    path('events/<int:event_id>/', public.event_detail, name='event_detail'),
    path('login/', accounts.login_view, name='login'),
    path('logout/', accounts.logout_view, name='logout'),
    path('signup/', accounts.signup_view, name='signup'),

    # Registered users
    path('events/<int:event_id>/buy/', public.buy, name='buy'),
    path('my/tickets/', public.my_tickets, name='my_tickets'),
    path('my/orders/<int:order_id>/refund/', public.request_refund, name='request_refund'),

    # Organizers
    path('organizer/events/', organizer.my_events, name='org_events'),
    path('organizer/events/new/', organizer.event_create, name='org_event_create'),
    path('organizer/events/<int:event_id>/', organizer.event_manage, name='org_event_manage'),
    path('organizer/events/<int:event_id>/edit/', organizer.event_edit, name='org_event_edit'),
    path('organizer/events/<int:event_id>/delete/', organizer.event_delete,
         name='org_event_delete'),
    path('organizer/events/<int:event_id>/prices/', organizer.set_prices, name='org_set_prices'),
    path('organizer/events/<int:event_id>/performers/', organizer.add_performer,
         name='org_add_performer'),
    path('organizer/events/<int:event_id>/performers/<int:performer_id>/remove/',
         organizer.remove_performer, name='org_remove_performer'),
    path('organizer/events/<int:event_id>/cancel/', organizer.request_cancellation,
         name='org_request_cancel'),

    # Admins
    path('manage/review/', admin.review, name='review'),
    path('manage/events/<int:event_id>/decide/', admin.decide_event, name='decide_event'),
    path('manage/refunds/<int:refund_id>/decide/', admin.decide_refund, name='decide_refund'),
    path('manage/cancellations/<int:request_id>/decide/', admin.decide_cancellation,
         name='decide_cancellation'),
    path('manage/organizers/<int:organizer_id>/verify/', admin.verify_organizer,
         name='verify_organizer'),
    path('manage/venues/', admin.venues, name='venues'),
    path('manage/venues/new/', admin.venue_form, name='venue_create'),
    path('manage/venues/<int:venue_id>/', admin.venue_detail, name='venue_detail'),
    path('manage/venues/<int:venue_id>/edit/', admin.venue_form, name='venue_edit'),
    path('manage/venues/<int:venue_id>/delete/', admin.venue_delete, name='venue_delete'),
    path('manage/venues/<int:venue_id>/add/<str:what>/', admin.venue_add, name='venue_add'),

    # Reports
    path('reports/sales/', reports.sales_report, name='sales_report'),
    path('reports/queries/', reports.queries, name='queries'),
]
