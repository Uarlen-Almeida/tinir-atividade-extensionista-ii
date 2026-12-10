from django.urls import path

from . import views
from . import agenda_views as agenda

urlpatterns = [
    path("diaristas/<int:pk>/agenda/", agenda.public_calendar, name="public_calendar"),
    path("diaristas/<int:pk>/agenda/solicitar/", agenda.booking_request, name="booking_request"),
    path("minha-agenda/", agenda.my_calendar, name="my_calendar"),
    path("minha-agenda/disponibilidade/", agenda.availability_edit, name="availability_edit"),
    path("minha-agenda/configuracoes/", agenda.calendar_settings, name="calendar_settings"),
    path("minha-agenda/revisar/", agenda.calendar_review, name="calendar_review"),
    path("minha-agenda/copiar/", agenda.calendar_copy, name="calendar_copy"),
    path("minha-agenda/registrar/", agenda.booking_manual, name="booking_manual"),
    path("agendamentos/", agenda.booking_list, name="booking_list"),
    path("agendamentos/<int:pk>/", agenda.booking_detail, name="booking_detail"),
    path("agendamentos/<int:pk>/<str:action>/", agenda.booking_action, name="booking_action"),
    path("", views.home, name="home"),
    path("diaristas/", views.profile_list, name="profiles"),
    path("diaristas/<int:pk>/", views.profile_detail, name="profile_detail"),
    path("diaristas/<int:pk>/contato/", views.professional_contact, name="professional_contact"),
    path("cadastro/", views.register, name="register"),
    path("entrar/", views.TinirLoginView.as_view(), name="login"),
    path("sair/", views.TinirLogoutView.as_view(), name="logout"),
    path("redefinir-senha/<uidb64>/<token>/", views.TinirPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("senha-alterada/", views.TinirPasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("minha-area/", views.dashboard, name="dashboard"),
    path("meu-perfil/", views.profile_edit, name="profile_edit"),
    path("oportunidades/", views.opportunity_list, name="opportunities"),
    path("oportunidades/nova/", views.opportunity_create, name="opportunity_create"),
    path("oportunidades/<int:pk>/editar/", views.opportunity_edit, name="opportunity_edit"),
    path("oportunidades/<int:pk>/encerrar/", views.opportunity_close, name="opportunity_close"),
    path("oportunidades/<int:pk>/contato/", views.opportunity_contact, name="opportunity_contact"),
    path("meus-dados/", views.privacy_request, name="privacy_request"),
    path("ajuda/", views.help_page, name="help"),
    path("cuidados/", views.safety_page, name="safety"),
    path("privacidade/", views.privacy_page, name="privacy"),
]

