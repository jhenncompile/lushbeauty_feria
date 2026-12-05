from django.urls import include, path

urlpatterns = [
    path("api/", include("apps.identity.api.urls")),
    path("api/v1/", include("apps.catalog.api.urls")),
    path("api/v1/", include("apps.commissions.api.urls")),
    path("api/v1/", include("apps.sales.api.urls")),
    path("api/v1/", include("apps.cashier.api.urls")),
    path("api/v1/", include("apps.analytics.api.urls")),
    path("api/v1/", include("apps.imports.api.urls")),
    path("api/v1/", include("apps.guard.api.urls")),
    path("api/v1/", include("apps.insight.api.urls")),
    path("api/v1/", include("apps.notifications.api.urls")),
    path("api/v1/", include("apps.decision_scenarios.api.urls")),
    path("api/v1/", include("apps.criteria_evaluation.api.urls")),
    path("api/v1/", include("apps.recommendations.api.urls")),
    path("api/v1/", include("apps.decision_outcomes.api.urls")),
    path("api/v1/", include("apps.payroll.api.urls")),
]
