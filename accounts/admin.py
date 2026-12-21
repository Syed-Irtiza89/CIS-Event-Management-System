from django.contrib import admin, messages

from .models import OrganizerRequest


@admin.register(OrganizerRequest)
class OrganizerRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'society_name', 'status', 'created_at', 'reviewed_by')
    list_filter = ('status',)
    search_fields = ('user__username', 'society_name')
    readonly_fields = ('reviewed_by', 'reviewed_at', 'created_at')
    actions = ['approve_requests', 'reject_requests']

    @admin.action(description='Approve selected requests (make users organizers)')
    def approve_requests(self, request, queryset):
        count = 0
        for req in queryset.filter(status=OrganizerRequest.STATUS_PENDING):
            req.approve(request.user)
            count += 1
        self.message_user(request, f'{count} request(s) approved.', messages.SUCCESS)

    @admin.action(description='Reject selected requests')
    def reject_requests(self, request, queryset):
        count = 0
        for req in queryset.filter(status=OrganizerRequest.STATUS_PENDING):
            req.reject(request.user)
            count += 1
        self.message_user(request, f'{count} request(s) rejected.', messages.SUCCESS)
