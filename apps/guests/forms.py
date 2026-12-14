from django import forms

from .models import Guest, GuestAccount


class GuestRegisterForm(forms.Form):
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20)
    email = forms.EmailField()
    id_type = forms.ChoiceField(choices=Guest.IdType.choices, initial=Guest.IdType.NATIONAL_ID)
    id_number = forms.CharField(max_length=50)
    nationality = forms.CharField(max_length=80, initial='Cambodian')
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    password_confirm = forms.CharField(widget=forms.PasswordInput, label='Confirm password')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')
        password_confirm = cleaned.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', 'Passwords do not match.')

        email = cleaned.get('email')
        if email and GuestAccount.objects.filter(email__iexact=email).exists():
            self.add_error('email', 'An account with this email already exists. Please log in instead.')
        return cleaned


class GuestLoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
