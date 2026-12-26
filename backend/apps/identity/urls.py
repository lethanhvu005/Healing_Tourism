from django.urls import path
from apps.identity.account_views import AccountActionRequestView, AccountActionConsumeView, PasswordChangeView, AvatarView, SharedAvatarView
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
    path('password/forgot/', AccountActionRequestView.as_view()),
    path('password/reset/', AccountActionConsumeView.as_view()),
    path('password/change/', PasswordChangeView.as_view()),
    path('email/request/', AccountActionRequestView.as_view(purpose='VERIFY')),
    path('email/verify/', AccountActionConsumeView.as_view(purpose='VERIFY')),
    path('me/avatar/', AvatarView.as_view()),
    path('avatars/<uuid:user_id>/<uuid:version>/', SharedAvatarView.as_view()),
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
