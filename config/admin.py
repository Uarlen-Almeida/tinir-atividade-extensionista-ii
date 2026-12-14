"""Navigation and overview for the existing Django administration."""
from urllib.parse import urlencode

from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig


class TinirAdminConfig(AdminConfig):
    default_site = "config.admin.TinirAdminSite"


# These entries supply presentation only. The admin supplies permissions and URLs.
MENU = {
    "Cadastros": {
        "market.user": ("Usuários", "users"),
        "market.professionalprofile": ("Perfis profissionais", "badge"),
        "market.neighborhood": ("Bairros", "map"),
        "market.service": ("Serviços", "case"),
    },
    "Agenda e trabalho": {
        "market.opportunity": ("Oportunidades", "clipboard"),
        "market.booking": ("Agendamentos", "calendar"),
        "market.availabilityslot": ("Disponibilidade", "clock"),
    },
    "Moderação": {
        "messaging.report": ("Denúncias de conversas", "flag"),
        "market.privacyrequest": ("Pedidos de privacidade", "lock"),
        "market.moderationlog": ("Decisões de moderação", "shield"),
    },
    "Sistema": {
        "market.usageevent": ("Eventos de uso", "activity"),
        "messaging.audit": ("Auditoria do piloto", "history"),
        "auth.group": ("Grupos de acesso", "key"),
    },
}

SUMMARY = {
    "market.user": ("Usuários", {}, "blue"),
    "market.professionalprofile": ("Perfis em análise", {"status__exact": "pending"}, "amber"),
    "market.neighborhood": ("Bairros ativos", {"active__exact": 1}, "green"),
    "messaging.report": ("Denúncias abertas", {"resolved_at__isnull": True}, "red"),
}


class TinirAdminSite(AdminSite):
    site_header = "Tinir — administração"
    site_title = "Administração do Tinir"
    index_title = "Visão geral"
    index_template = "admin/overview.html"
    enable_nav_sidebar = False  # Replaced by the same sidebar on every staff page.

    def each_context(self, request):
        context = super().each_context(request)
        if not context["has_permission"]:
            return context

        available = {
            item["model"]._meta.label_lower: item
            for app in context["available_apps"] for item in app["models"]
            if item["admin_url"] or item["add_url"]
        }
        sections = {}
        for section, entries in MENU.items():
            for key, (label, icon) in entries.items():
                item = available.pop(key, None)
                if item:
                    sections.setdefault(section, []).append(dict(item, name=label, icon=icon))
        # Keep newly registered models reachable without granting additional access.
        if available:
            sections["Outros"] = [dict(item, icon="folder") for item in available.values()]

        for items in sections.values():
            for item in items:
                item["url"] = item["admin_url"] or item["add_url"]
                if request.path.startswith(item["url"]):
                    item["current"] = True
                    context["current_item"] = item
        context["menu_sections"] = sections
        context["show_menu_search"] = sum(map(len, sections.values())) > 6
        return context

    def index(self, request, extra_context=None):
        response = super().index(request, extra_context)
        context = response.context_data
        visible = {
            item["model"]._meta.label_lower: item
            for items in context["menu_sections"].values() for item in items
            if item["admin_url"]
        }
        cards = []
        for key, (label, filters, color) in SUMMARY.items():
            item = visible.get(key)
            if item:
                queryset = self.get_model_admin(item["model"]).get_queryset(request)
                cards.append({
                    "label": label, "icon": item["icon"], "color": color,
                    "count": queryset.filter(**filters).count(),
                    "url": item["admin_url"] + ("?" + urlencode(filters) if filters else ""),
                })
        context["cards"] = cards

        recent = []
        for entry in context["log_entries"].filter(user=request.user)[:10]:
            if entry.content_type:
                item = visible.get(".".join(entry.content_type.natural_key()))
                if item:
                    recent.append((entry, item))
        context["recent"] = recent
        return response
