from django.urls import path
from django.views.static import serve
from django.conf import settings
from django.conf.urls.static import static
from momcare_app import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/checkins", views.checkins, name="checkins"),
    path("api/summary", views.summary, name="summary"),
    path("api/epds", views.epds, name="epds"),
    path("api/posts", views.posts, name="posts"),
    path("api/posts/<int:post_id>/like", views.like_post, name="like_post"),
    path("api/posts/<int:post_id>/comments", views.comments, name="comments"),
    path("api/ai-consult", views.ai_consult, name="ai_consult"),
    path("api/dashboard-record", views.dashboard_record, name="dashboard_record"),
    path("api/dashboard-data", views.dashboard_data, name="dashboard_data"),
    path("api/dashboard-analysis", views.dashboard_analysis, name="dashboard_analysis"),
    path("manus-routes.json", views.route_manifest, name="route_manifest"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / "momcare" / "static")
