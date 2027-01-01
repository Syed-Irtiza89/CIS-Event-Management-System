from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from events.models import UserProfile

from .models import OrganizerRequest
from .utils import get_role, user_from_uid_and_token


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ('student_id', 'phone', 'department')


class UserSerializer(serializers.ModelSerializer):
    """The logged-in user. `role`, `username` and `email` are read-only here."""

    role = serializers.SerializerMethodField()
    profile = ProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'profile')
        read_only_fields = ('id', 'username', 'email')

    def get_role(self, obj):
        return get_role(obj)

    def update(self, instance, validated_data):
        profile_data = validated_data.pop('profile', {})
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if profile_data:
            profile, _ = UserProfile.objects.get_or_create(
                user=instance, defaults={'role': UserProfile.ROLE_STUDENT}
            )
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()
        return instance


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, style={'input_type': 'password'})
    # profile fields
    student_id = serializers.CharField(max_length=20, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    department = serializers.CharField(max_length=100, required=False, allow_blank=True)
    # NOTE: there is deliberately no `role` field. Everyone signs up as a student.

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value

    def validate_email(self, value):
        value = value.lower()
        allowed = settings.ALLOWED_EMAIL_DOMAINS
        if allowed and value.split('@')[-1] not in allowed:
            raise serializers.ValidationError('Please use your university email address.')
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Passwords do not match.'})
        validate_password(attrs['password'], user=User(username=attrs['username'], email=attrs['email']))
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data.pop('password2')
        profile_data = {k: validated_data.pop(k) for k in ('student_id', 'phone', 'department') if k in validated_data}
        user = User.objects.create_user(
            password=password, is_active=not settings.REQUIRE_EMAIL_VERIFICATION, **validated_data
        )
        UserProfile.objects.create(user=user, role=UserProfile.ROLE_STUDENT, **profile_data)
        return user


class LoginSerializer(serializers.Serializer):
    """Log in with username OR email, plus password."""

    login = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        login = attrs['login'].strip()
        username = login
        if '@' in login:
            match = User.objects.filter(email__iexact=login).first()
            username = match.username if match else login
        user = authenticate(request=self.context.get('request'), username=username, password=attrs['password'])
        if user is None:
            # Right password but account not activated yet? Say so (only reveals this to the password owner).
            pending = User.objects.filter(username=username, is_active=False).first()
            if pending and pending.check_password(attrs['password']):
                raise serializers.ValidationError('Please verify your email first. Check your inbox for the link.')
            raise serializers.ValidationError('Invalid username/email or password.')
        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate_new_password(self, value):
        validate_password(value, user=self.context['request'].user)
        return value


class OrganizerRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizerRequest
        fields = ('id', 'society_name', 'reason', 'status', 'created_at', 'reviewed_at')
        read_only_fields = ('id', 'status', 'created_at', 'reviewed_at')

    def validate(self, attrs):
        user = self.context['request'].user
        if get_role(user) != UserProfile.ROLE_STUDENT:
            raise serializers.ValidationError('Only students can request the organizer role.')
        if OrganizerRequest.objects.filter(user=user, status=OrganizerRequest.STATUS_PENDING).exists():
            raise serializers.ValidationError('You already have a pending request.')
        return attrs


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        user = user_from_uid_and_token(attrs['uid'], attrs['token'])
        if user is None:
            raise serializers.ValidationError('This reset link is invalid or has expired.')
        validate_password(attrs['new_password'], user=user)
        attrs['user'] = user
        return attrs


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', default=None, read_only=True)

    class Meta:
        from .models import AuditLog as _AuditLog

        model = _AuditLog
        fields = ('id', 'username', 'event', 'detail', 'ip_address', 'created_at')
