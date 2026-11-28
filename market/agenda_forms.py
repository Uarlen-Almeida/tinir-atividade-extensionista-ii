import uuid
from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import AvailabilitySlot, Booking


class DayPeriodForm(forms.Form):
    date = forms.DateField(label="Data", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    period = forms.ChoiceField(label="Quando?", choices=Booking.Period.choices, widget=forms.RadioSelect)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["date"].widget.attrs.update(min=today.isoformat(), max=(today + timedelta(days=30)).isoformat())


class AvailabilityForm(DayPeriodForm):
    state = forms.ChoiceField(label="Posso atender?", choices=AvailabilitySlot.State.choices, widget=forms.RadioSelect)


class ManualBookingForm(DayPeriodForm):
    private_note = forms.CharField(label="Nome ou referência privada (opcional)", max_length=160, required=False,
                                  help_text="Somente você verá esta anotação. Evite endereço completo e dados sensíveis.")
    key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    agree = forms.BooleanField(label="Já combinei este serviço. Quero ocupar os períodos selecionados.")


class RequestBookingForm(DayPeriodForm):
    key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    consent = forms.BooleanField(label="Também quero compartilhar meu telefone com este profissional (opcional).", required=False)

    def __init__(self, *args, profile, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date"].widget.attrs["min"] = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.fields["service"] = forms.ModelChoiceField(queryset=profile.services.filter(active=True), label="Serviço")
        self.fields["neighborhood"] = forms.ModelChoiceField(queryset=profile.neighborhoods.filter(active=True), label="Bairro")
        self.order_fields(["date", "period", "service", "neighborhood", "consent", "key"])


class PublicationForm(forms.Form):
    publish = forms.BooleanField(label="Mostrar minha disponibilidade no perfil", required=False)


class CopyWeekForm(forms.Form):
    start = forms.DateField(widget=forms.HiddenInput)
    agree = forms.BooleanField(label="Revisei a prévia. Quero copiar somente esses períodos.")
