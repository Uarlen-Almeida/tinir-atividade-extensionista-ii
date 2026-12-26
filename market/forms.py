import re
from datetime import timedelta

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db.models import Q
from django.utils import timezone

from .models import Neighborhood, Opportunity, PrivacyRequest, ProfessionalProfile, Service, User, normalize_phone
from .services.agenda import AGENDA_HORIZON_DAYS


PHONE_INPUT_LENGTH = 20


class RegisterForm(UserCreationForm):
    phone = forms.CharField(label="Celular com DDD", max_length=PHONE_INPUT_LENGTH)
    role = forms.ChoiceField(
        label="Quero usar o Tinir como",
        choices=[(User.Role.PROFESSIONAL, "Diarista"), (User.Role.CLIENT, "Cliente")],
    )
    accepted_privacy = forms.BooleanField(
        label="Li como meus dados serão usados no piloto",
        error_messages={"required": "Leia e aceite as informações de privacidade para continuar."},
    )

    class Meta:
        model = User
        fields = ["full_name", "phone", "role", "password1", "password2"]
        labels = {"full_name": "Nome completo", "phone": "Celular com DDD", "role": "Quero usar o Tinir como"}

    def clean_phone(self):
        value = normalize_phone(self.cleaned_data["phone"])
        if User.objects.filter(phone=value).exists():
            raise forms.ValidationError("Este telefone já tem cadastro.")
        return value

    def save(self, commit=True):
        user = super().save(commit=False)
        user.accepted_privacy_at = timezone.now()
        user.city = "Ariquemes"
        if commit:
            user.save()
        return user


class PhoneAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Celular com DDD", max_length=PHONE_INPUT_LENGTH,
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "username"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # AuthenticationForm usa o tamanho do número já normalizado, sem a máscara.
        phone = self.fields["username"]
        phone.max_length = phone.widget.attrs["maxlength"] = PHONE_INPUT_LENGTH

    def clean_username(self):
        try:
            return normalize_phone(self.cleaned_data["username"])
        except forms.ValidationError:
            raise forms.ValidationError("Informe um telefone brasileiro com DDD.")


class ProfileNeighborhoodChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name if obj.active else f"{obj.name} (inativo)"


class ProfileForm(forms.ModelForm):
    services = forms.ModelMultipleChoiceField(
        queryset=Service.objects.filter(active=True),
        widget=forms.CheckboxSelectMultiple,
        label="Tipos de serviço",
    )
    neighborhoods = ProfileNeighborhoodChoiceField(
        queryset=Neighborhood.objects.filter(active=True),
        widget=forms.CheckboxSelectMultiple,
        label="Bairros onde atende",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["neighborhoods"].queryset = Neighborhood.objects.filter(
                Q(active=True) | Q(professionals=self.instance),
            ).distinct()

    class Meta:
        model = ProfessionalProfile
        fields = ["display_name", "description", "services", "neighborhoods", "availability", "publish_profile", "publish_phone"]
        labels = {
            "display_name": "Nome para exibir",
            "description": "Conte sobre seu trabalho",
            "availability": "Dias e turnos em que costuma atender",
            "publish_profile": "Quero que meu perfil apareça na busca após aprovação",
            "publish_phone": "Autorizo que meu WhatsApp seja acessível pelo botão de contato",
        }
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class DatePeriodSearchForm(forms.Form):
    max_days = None
    date = forms.DateField(
        label="Data", required=False, input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    period = forms.ChoiceField(label="Período", required=False, choices=[("", "Todos os períodos"), *Opportunity.ServicePeriod.choices])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.today = timezone.localdate()
        attrs = self.fields["date"].widget.attrs
        attrs["min"] = self.today.isoformat()
        if self.max_days is not None:
            attrs["max"] = (self.today + timedelta(days=self.max_days)).isoformat()

    def clean_date(self):
        selected = self.cleaned_data["date"]
        if selected and selected < self.today:
            raise forms.ValidationError("Escolha a data de hoje ou uma data futura.")
        if selected and self.max_days is not None and selected > self.today + timedelta(days=self.max_days):
            raise forms.ValidationError(f"Escolha uma data dentro dos próximos {self.max_days} dias.")
        return selected


class AgendaSearchForm(DatePeriodSearchForm):
    max_days = AGENDA_HORIZON_DAYS


class OpportunitySearchForm(DatePeriodSearchForm):
    field_order = ("service", "neighborhood", "date", "period")
    service = forms.ModelChoiceField(queryset=Service.objects.filter(active=True), label="Serviço",
                                     required=False, empty_label="Todos os serviços")
    neighborhood = forms.ModelChoiceField(queryset=Neighborhood.objects.filter(active=True), label="Bairro",
                                          required=False, empty_label="Todos os bairros")


class ProfileSearchForm(OpportunitySearchForm):
    max_days = AGENDA_HORIZON_DAYS
    neighborhood = forms.ModelChoiceField(
        queryset=Neighborhood.objects.filter(active=True), label="Bairro atendido",
        required=False, empty_label="Todos os bairros",
    )


class OpportunityForm(forms.ModelForm):
    service = forms.ModelChoiceField(queryset=Service.objects.filter(active=True), label="Serviço")
    neighborhood = forms.ModelChoiceField(queryset=Neighborhood.objects.filter(active=True), label="Bairro do serviço")
    service_date = forms.DateField(label="Data do serviço", input_formats=["%Y-%m-%d"],
                                   widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    service_period = forms.ChoiceField(label="Período", choices=[("", "Selecione o período"), *Opportunity.ServicePeriod.choices])
    allow_contact = forms.BooleanField(label="Também autorizo contato pelo WhatsApp (opcional)", required=False)

    class Meta:
        model = Opportunity
        fields = ["service", "neighborhood", "service_date", "service_period", "description", "allow_contact"]
        labels = {"description": "O que precisa ser feito"}
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service_date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_service_date(self):
        value = self.cleaned_data["service_date"]
        if value < timezone.localdate():
            raise forms.ValidationError("Escolha a data de hoje ou uma data futura.")
        return value

    def clean_description(self):
        value = self.cleaned_data["description"].strip()
        # Endereço e contato direto devem ser combinados depois, em canal privado.
        if re.search(r"\b(?:rua|avenida|av\.|n[º°o]\s*\d+|whats(?:app)?\s*\d|\d{2}\s?9?\d{4}[-\s]?\d{4})\b", value, re.I):
            raise forms.ValidationError("Não inclua endereço completo ou telefone; combine esses dados em particular.")
        return value


class PrivacyRequestForm(forms.ModelForm):
    class Meta:
        model = PrivacyRequest
        fields = ["kind", "detail"]
        labels = {"kind": "O que você precisa?", "detail": "Explique, se desejar"}
        widgets = {"detail": forms.Textarea(attrs={"rows": 3})}

