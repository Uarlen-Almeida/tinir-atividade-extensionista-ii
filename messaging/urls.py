from django.urls import path
from . import views
urlpatterns = [
    path("", views.inbox, name="chat_inbox"),
    path("validacao/", views.verification, name="pilot_verification"),
    path("iniciar/<str:source>/<int:pk>/", views.start, name="chat_start"),
    path("<uuid:pk>/", views.detail, name="chat_detail"),
    path("<uuid:pk>/mensagens/", views.feed, name="chat_feed"),
    path("<uuid:pk>/enviar/", views.send, name="chat_send"),
    path("<uuid:pk>/acao/<str:action>/", views.action, name="chat_action"),
    path("<uuid:pk>/denunciar/<int:message_id>/", views.report, name="chat_report"),
]
