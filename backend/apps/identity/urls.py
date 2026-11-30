from django.urls import path
from apps.identity.views import (
    CsrfTokenView,
    DeleteAccountRequestView,
    LoginView,
    LogoutView,
    MeView,
    MfaEnrollView,
    MfaVerifyView,
    PrivacyExportView,
    RegisterView,
)

urlpatterns = [
    path("csrf/", CsrfTokenView.as_view()),
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("mfa/enroll/", MfaEnrollView.as_view()),
    path("mfa/verify/", MfaVerifyView.as_view()),
    path("me/", MeView.as_view()),
    path("me/delete-request/", DeleteAccountRequestView.as_view()),
    path("me/export/", PrivacyExportView.as_view()),
]
