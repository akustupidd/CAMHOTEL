from django import forms
from django.forms import BaseFormSet, formset_factory
from django.utils import timezone

from apps.guests.models import Guest
from apps.rooms.models import Room, RoomType

from .models import Booking, Reservation


def _bootstrap_widgets(form):
    for field in form.fields.values():
        css_class = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
        field.widget.attrs['class'] = css_class


class GuestDetailsForm(forms.Form):
    """Guest contact/ID details shared by every room in one reservation."""

    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20)
    email = forms.EmailField(required=False)
    id_type = forms.ChoiceField(choices=Guest.IdType.choices, initial=Guest.IdType.NATIONAL_ID)
    id_number = forms.CharField(max_length=50)
    nationality = forms.CharField(max_length=80, initial='Cambodian')
    special_requests = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap_widgets(self)


class StaffGuestDetailsForm(GuestDetailsForm):
    source = forms.ChoiceField(choices=Reservation.Source.choices, initial=Reservation.Source.WALK_IN)


class ReservationExtrasForm(forms.Form):
    """Just the non-identity fields, used when booking through the guest portal --
    the guest's profile (name/phone/ID) is already known, so there's no need to ask again."""

    special_requests = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap_widgets(self)


class RoomRequestForm(forms.Form):
    """One room-and-dates request within a (possibly multi-room) reservation.

    All fields are optional at the field level -- emptiness is only an error if the
    row was partially filled in (see clean()). This lets a formset render several
    blank rows and treat untouched ones as "not requested" rather than invalid.
    """

    room_type = forms.ModelChoiceField(queryset=RoomType.objects.all(), required=False, label='Room type')
    check_in = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    check_out = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    num_guests = forms.IntegerField(min_value=1, initial=1, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap_widgets(self)

    def clean(self):
        cleaned = super().clean()
        room_type = cleaned.get('room_type')
        check_in = cleaned.get('check_in')
        check_out = cleaned.get('check_out')
        num_guests = cleaned.get('num_guests') or 1
        cleaned['num_guests'] = num_guests

        if not (room_type or check_in or check_out):
            # Row untouched -- fine, it just won't be booked.
            return cleaned

        if not room_type:
            self.add_error('room_type', 'Room type is required.')
        if not check_in:
            self.add_error('check_in', 'Check-in is required.')
        if not check_out:
            self.add_error('check_out', 'Check-out is required.')
        if check_in and check_out:
            if check_out <= check_in:
                raise forms.ValidationError('Check-out date must be after check-in date.')
            if check_in < timezone.localdate():
                raise forms.ValidationError('Check-in date cannot be in the past.')
        if room_type and num_guests > room_type.max_occupancy:
            raise forms.ValidationError(
                f'{room_type.name} rooms sleep at most {room_type.max_occupancy} guest(s).'
            )
        return cleaned

    def is_filled(self):
        return bool(self.cleaned_data.get('room_type'))

    def find_available_room(self, exclude_room_ids=()):
        """Return the first Room of the chosen type free for the whole stay, or None.

        exclude_room_ids lets a caller resolving several rows of the same formset
        avoid handing out the same physical room to two rows in one submission.
        """
        room_type = self.cleaned_data['room_type']
        check_in = self.cleaned_data['check_in']
        check_out = self.cleaned_data['check_out']

        booked_room_ids = set(
            Booking.objects.filter(
                room__room_type=room_type,
                status__in=Booking.BLOCKING_STATUSES,
                check_in__lt=check_out,
                check_out__gt=check_in,
            ).values_list('room_id', flat=True)
        )
        booked_room_ids |= set(exclude_room_ids)

        return (
            Room.objects.filter(room_type=room_type)
            .exclude(id__in=booked_room_ids)
            .exclude(status=Room.Status.MAINTENANCE)
            .order_by('number')
            .first()
        )


class BaseRoomRequestFormSet(BaseFormSet):
    def clean(self):
        if any(self.errors):
            return
        if not any(form.is_filled() for form in self.forms):
            raise forms.ValidationError('Add at least one room to your booking.')


RoomRequestFormSet = formset_factory(RoomRequestForm, formset=BaseRoomRequestFormSet, extra=3)
