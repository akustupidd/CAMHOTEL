from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'

    def ready(self):
        from django.contrib.auth import get_user_model
        from django.db.models.signals import post_save

        from . import permissions

        # Not post_migrate: that signal fires once per app in INSTALLED_APPS order, and
        # since accounts is registered before payments/reports, permissions for THOSE
        # apps' Meta.permissions wouldn't exist yet on a fresh migrate. Group<->permission
        # sync instead runs explicitly via `manage.py sync_role_groups` (also called by
        # seed_demo). Group *membership* has no such ordering dependency, so that part is
        # safe to keep as a signal.
        post_save.connect(permissions.sync_user_group, sender=get_user_model())
