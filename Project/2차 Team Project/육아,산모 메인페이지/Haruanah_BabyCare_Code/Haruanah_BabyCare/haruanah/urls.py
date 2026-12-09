from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='babycare:home', permanent=False)),
    path('baby-care/', include('babycare.urls')),
]
