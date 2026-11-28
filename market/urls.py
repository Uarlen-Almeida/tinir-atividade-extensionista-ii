from django.urls import path

from . import views

urlpatterns = [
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
    path("oportunidades/nova/", views.opportunity_create, name="opportunity_create"),
    path("oportunidades/<int:pk>/editar/", views.opportunity_edit, name="opportunity_edit"),
    path("oportunidades/<int:pk>/encerrar/", views.opportunity_close, name="opportunity_close"),
    path("oportunidades/<int:pk>/contato/", views.opportunity_contact, name="opportunity_contact"),
    path("meus-dados/", views.privacy_request, name="privacy_request"),
    path("ajuda/", views.help_page, name="help"),
    path("privacidade/", views.privacy_page, name="privacy"),
]

