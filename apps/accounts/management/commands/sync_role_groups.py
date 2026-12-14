from django.core.management.base import BaseCommand

from apps.accounts.permissions import sync_all_users, sync_role_groups


class Command(BaseCommand):
    help = (
        'Create/update the Admin, Manager, and Receptionist Groups with their default '
        'permissions (payments.issue_refund, reports.view_financial_reports, ...), and '
        'backfill group membership for any users that predate this. Run after every '
        'migrate that adds or changes a Meta.permissions entry.'
    )

    def handle(self, *args, **options):
        sync_role_groups()
        sync_all_users()
        self.stdout.write(self.style.SUCCESS('Role groups synced.'))
