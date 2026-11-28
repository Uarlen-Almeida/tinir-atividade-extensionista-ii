import uuid
from django import forms
from .models import Report


class MessageForm(forms.Form):
    body = forms.CharField(label="Sua mensagem", max_length=2000, widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Escreva sua mensagem…", "autocomplete": "off"}))
    key = forms.UUIDField(initial=uuid.uuid4, widget=forms.HiddenInput)


class ReportForm(forms.Form):
    reason = forms.ChoiceField(label="Qual é o problema?", choices=Report.Reason.choices)
    detail = forms.CharField(label="Conte o que aconteceu (opcional)", required=False, max_length=1000, widget=forms.Textarea(attrs={"rows": 4}))
    acknowledge = forms.BooleanField(label="Entendo que esta mensagem e minha descrição serão encaminhadas à organização para análise.")


class VerificationForm(forms.Form):
    method = forms.ChoiceField(label="Como confirmou?", choices=[("known_contact", "Contato direto por canal conhecido"), ("in_person", "Conversa presencial e confirmação do contato")])
    reason = forms.CharField(label="Registro resumido", max_length=300, help_text="Registre o procedimento. Não copie documentos, senhas ou dados sensíveis.", widget=forms.Textarea(attrs={"rows": 3}))
    confirmed = forms.BooleanField(label="Confirmei o acesso ao contato informado e a participação desta pessoa no piloto.")


class RevokeForm(forms.Form):
    reason = forms.CharField(label="Motivo da suspensão da validação", max_length=300, widget=forms.Textarea(attrs={"rows": 3}))
