from django.contrib.auth.models import User
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from django.conf import settings

from .models import AuditLog, OrganizerRequest
from .permissions import IsAdminRole, IsStudent
from .serializers import (
    AuditLogSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    OrganizerRequestSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserSerializer,
)
from .utils import (
    log_event,
    send_password_reset_email,
    send_verification_email,
    user_from_uid_and_token,
)


class AuthRateThrottle(AnonRateThrottle):
    """Slows down brute-force guessing on register/login/reset (see REST_FRAMEWORK in settings)."""

    scope = 'auth'


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_event(request, 'register', user=user)
        if settings.REQUIRE_EMAIL_VERIFICATION:
            send_verification_email(user)
            return Response(
                {'detail': 'Account created. Check your email for a link to verify your address.',
                 'user': UserSerializer(user).data},
                status=status.HTTP_201_CREATED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data}, status=status.HTTP_201_CREATED)


class VerifyEmailView(APIView):
    """The link in the verification email points here (GET), so it works straight from a browser."""

    permission_classes = [AllowAny]

    def get(self, request, uid, token):
        user = user_from_uid_and_token(uid, token)
        if user is None:
            return Response({'detail': 'This verification link is invalid or has expired.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=['is_active'])
            log_event(request, 'email_verified', user=user)
        return Response({'detail': 'Email verified. You can now log in.'})


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=serializer.validated_data['email'], is_active=False).first()
        if user:
            send_verification_email(user)
        # Same answer either way, so nobody can use this to find out which emails are registered.
        return Response({'detail': 'If that account is waiting for verification, a new email has been sent.'})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            attempted = str(request.data.get('login', ''))[:100]
            log_event(request, 'login_failed', detail=f'login: {attempted}')
            serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        log_event(request, 'login_success', user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data})


class LogoutView(APIView):
    def post(self, request):
        log_event(request, 'logout')
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """The logged-in user's own account and profile."""

    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        Token.objects.filter(user=request.user).delete()  # old token stops working
        token = Token.objects.create(user=request.user)
        log_event(request, 'password_changed')
        return Response({'token': token.key})


class PasswordResetRequestView(APIView):
    """Step 1: ask for a reset email."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=serializer.validated_data['email'], is_active=True).first()
        if user:
            send_password_reset_email(user)
            log_event(request, 'password_reset_requested', user=user)
        # Same answer either way (does not reveal which emails exist).
        return Response({'detail': 'If an account with that email exists, a reset link has been sent.'})


class PasswordResetConfirmView(APIView):
    """Step 2: send uid + token (from the email) + the new password."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        Token.objects.filter(user=user).delete()  # log out everywhere
        log_event(request, 'password_reset', user=user)
        return Response({'detail': 'Password updated. You can now log in.'})


class OrganizerRequestView(generics.ListCreateAPIView):
    """Students: submit a request (POST) and see their own requests (GET)."""

    serializer_class = OrganizerRequestSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsStudent()]
        return super().get_permissions()

    def get_queryset(self):
        return OrganizerRequest.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        obj = serializer.save(user=self.request.user)
        log_event(self.request, 'organizer_requested', detail=obj.society_name)


class AuditLogView(generics.ListAPIView):
    """Admins only: the 200 most recent security events. Optional filters: ?event=login_failed&username=ali"""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user')
        event = self.request.query_params.get('event')
        username = self.request.query_params.get('username')
        if event:
            qs = qs.filter(event=event)
        if username:
            qs = qs.filter(user__username=username)
        return qs[:200]
