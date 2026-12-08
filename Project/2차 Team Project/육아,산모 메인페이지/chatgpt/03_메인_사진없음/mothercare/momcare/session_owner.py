from django.contrib.auth.models import User


def session_owner(request):
    id = request.session.get("session_id")
    if id:
        owners = User.objects.filter(username=id, is_active=True, is_staff=False)
        if owners:
            return owners[0]
    return None
