from django import forms

from .models import MaintenanceTicket


class MaintenanceTicketForm(forms.Form):
    description = forms.CharField(widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}))
    priority = forms.ChoiceField(
        choices=MaintenanceTicket.Priority.choices, initial=MaintenanceTicket.Priority.MEDIUM,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
