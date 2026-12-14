from django.db import models


class ReportsPermissions(models.Model):
    """Not a real table -- exists only to carry an app-level custom permission.
    Reports has no data of its own (see README); this is the standard Django
    pattern for a permission that isn't naturally tied to one model."""

    class Meta:
        managed = False
        default_permissions = ()
        permissions = [
            ('view_financial_reports', 'Can view financial reports and revenue charts'),
        ]
