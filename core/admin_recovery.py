import os
import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache


@never_cache
@require_http_methods(["GET", "POST"])
def admin_account_recovery(request):
    """
    Temporary, token-protected administrator recovery page.
    Remove this view and its URL after recovering the account.
    """
    expected_token = os.environ.get("ADMIN_RECOVERY_TOKEN", "")

    if len(expected_token) < 32:
        return HttpResponse(
            "Administrator recovery is not enabled. Set a random "
            "ADMIN_RECOVERY_TOKEN of at least 32 characters in Render.",
            status=404,
            content_type="text/plain",
        )

    error = None

    if request.method == "POST":
        supplied_token = request.POST.get("recovery_token", "")
        if not secrets.compare_digest(supplied_token, expected_token):
            error = "The recovery token is incorrect."
        else:
            username = request.POST.get("username", "").strip()
            email = request.POST.get("email", "").strip()
            password = request.POST.get("password", "")

            User = get_user_model()

            if not username or not email or not password:
                error = "Please complete every field."
            else:
                user = User.objects.filter(username=username).first()

                if user and not (user.is_staff and user.is_superuser):
                    error = (
                        "That username already belongs to a non-admin account. "
                        "Choose a different username."
                    )
                else:
                    candidate = user or User(username=username, email=email)
                    candidate.email = email
                    try:
                        validate_password(password, candidate)
                    except ValidationError as exc:
                        error = " ".join(exc.messages)
                    else:
                        candidate.is_staff = True
                        candidate.is_superuser = True
                        candidate.is_active = True
                        candidate.set_password(password)
                        candidate.save()
                        return render(
                            request,
                            "admin_recovery.html",
                            {"success": True},
                        )

    response = render(
        request,
        "admin_recovery.html",
        {"error": error, "success": False},
    )
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
