"""Keeps Django's Group/Permission system in sync with the CAMHOTEL role model.

Roles (accounts.User.Role) stay the coarse gate used by manager_required/admin_required.
Groups + custom Meta.permissions are the finer layer on top -- e.g. a Receptionist can be
granted `payments.issue_refund` individually without becoming a full Manager.
"""
from django.contrib.auth.models import Group, Permission

ROLE_GROUP_PERMISSIONS = {
    'ADMIN': ['payments.issue_refund', 'reports.view_financial_reports'],
    'MANAGER': ['payments.issue_refund', 'reports.view_financial_reports'],
    'RECEPTIONIST': [],
}


def _group_name(role):
    return role.title()


def sync_role_groups(sender=None, **kwargs):
    """post_migrate handler: create/update one Group per role with its default permissions."""
    for role, codenames in ROLE_GROUP_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=_group_name(role))
        perms = []
        for codename_path in codenames:
            app_label, codename = codename_path.split('.')
            try:
                perms.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
            except Permission.DoesNotExist:
                # Permission's ContentType migration hasn't run yet in this post_migrate pass.
                continue
        group.permissions.set(perms)


def sync_user_group(sender, instance, **kwargs):
    """post_save handler on User: keep group membership matching the current role."""
    role_group_names = [_group_name(role) for role in ROLE_GROUP_PERMISSIONS]
    instance.groups.remove(*Group.objects.filter(name__in=role_group_names))
    if instance.role:
        group, _ = Group.objects.get_or_create(name=_group_name(instance.role))
        instance.groups.add(group)


def sync_all_users():
    """Backfill group membership for users that existed before this signal was wired up."""
    from django.contrib.auth import get_user_model

    for user in get_user_model().objects.all():
        sync_user_group(sender=None, instance=user)
