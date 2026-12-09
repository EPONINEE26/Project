from django.urls import path

from momcare import family_views, views

app_name = "momcare"
urlpatterns = [
    path("care/baby-plan/", views.baby_plan, name="baby_plan"),
    path("customer-center/", views.customer_center, name="customer_center"),
    path("customer-center/inquiries/", views.inquiries, name="inquiries"),
    path("family/", family_views.family, name="family"),
    path("growth/", family_views.growth, name="growth"),
    path("photos/", family_views.photos, name="photos"),
    path("photos/<int:pk>/image/", family_views.photo_file, name="photo_file"),
    path("foods/", family_views.foods, name="foods"),
    path("checklist/", family_views.checklist, name="checklist"),
    path("checklist/<int:pk>/update/", family_views.task_update, name="task_update"),
    path("records/<str:kind>/<int:pk>/delete/", family_views.record_delete, name="record_delete"),
    path("care/", views.care, name="care"),
    path("", views.home, name="home"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("signup/", views.signup, name="signup"),
    path("status/", views.status, name="status"),
    path("mood/", views.mood, name="mood"),
    path("nutrition/", views.articles, name="articles"),
    path("support/", views.support, name="support"),
    path("clinics/", views.clinics, name="clinics"),
    path("chat/", views.chat, name="chat"),
    path("chat/answer/", views.chat_answer, name="chat_answer"),
    path("board/", views.board, name="board"),
    path("board/new/", views.post_write, name="post_write"),
    path("board/<int:pk>/", views.post_detail, name="post_detail"),
    path("board/<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("board/<int:pk>/delete/", views.post_delete, name="post_delete"),
]
