from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from events.models import Event, UserProfile

from .models import AuditLog, OrganizerRequest
from .permissions import IsEventOrganizerOrAdmin, IsOrganizer, IsStudent
from .utils import get_role, make_uid_and_token

PASSWORD = 'Str0ng!Passw0rd'


def make_user(username, role=None, **extra):
    user = User.objects.create_user(username=username, password=PASSWORD, email=f'{username}@uni.edu', **extra)
    if role:
        UserProfile.objects.create(user=user, role=role)
    return user


class ThrottleSafeTestCase(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # throttle counters live in the cache; start every test fresh


@override_settings(REQUIRE_EMAIL_VERIFICATION=False)
class RegisterLoginTests(ThrottleSafeTestCase):
    def register(self, username='ali', **extra):
        data = {'username': username, 'email': f'{username}@uni.edu', 'password': PASSWORD, 'password2': PASSWORD,
                'student_id': 'CIS-001', **extra}
        return self.client.post(reverse('accounts:register'), data)

    def test_register_creates_student_with_profile(self):
        res = self.register()
        self.assertEqual(res.status_code, 201)
        user = User.objects.get(username='ali')
        self.assertEqual(user.profile.role, UserProfile.ROLE_STUDENT)
        self.assertEqual(user.profile.student_id, 'CIS-001')
        self.assertEqual(res.data['user']['role'], 'student')

    def test_cannot_choose_role_at_signup(self):
        self.register(role='organizer')
        self.assertEqual(User.objects.get(username='ali').profile.role, UserProfile.ROLE_STUDENT)

    def test_password_mismatch_and_duplicates_rejected(self):
        bad = self.client.post(reverse('accounts:register'), {'username': 'x', 'email': 'x@uni.edu',
                                                     'password': PASSWORD, 'password2': 'nope'})
        self.assertEqual(bad.status_code, 400)
        self.register()
        self.assertEqual(self.register().status_code, 400)  # same username + email

    @override_settings(ALLOWED_EMAIL_DOMAINS=['uni.edu'])
    def test_email_domain_restriction(self):
        res = self.client.post(reverse('accounts:register'), {'username': 'z', 'email': 'z@gmail.com',
                                                     'password': PASSWORD, 'password2': PASSWORD})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.register().status_code, 201)

    def test_login_with_username_or_email_and_wrong_password(self):
        self.register()
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD}).status_code, 200)
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ALI@uni.edu', 'password': PASSWORD}).status_code, 200)
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'bad'}).status_code, 400)

    def test_sample_data_style_users_can_login(self):
        make_user('sara', UserProfile.ROLE_STUDENT)  # users created by Student 1's load_sample_data work too
        res = self.client.post(reverse('accounts:login'), {'login': 'sara', 'password': PASSWORD})
        self.assertEqual(res.status_code, 200)

    def test_me_logout_flow(self):
        token = self.register().data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.client.get(reverse('accounts:me')).data['username'], 'ali')
        self.assertEqual(self.client.post(reverse('accounts:logout')).status_code, 204)
        self.assertEqual(self.client.get(reverse('accounts:me')).status_code, 401)

    def test_me_requires_login(self):
        self.assertEqual(self.client.get(reverse('accounts:me')).status_code, 401)

    def test_cannot_change_role_via_me(self):
        token = self.register().data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        res = self.client.patch(reverse('accounts:me'), {'role': 'organizer', 'first_name': 'Ali',
                                                'profile': {'phone': '0300'}}, format='json')
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(username='ali')
        self.assertEqual(user.profile.role, UserProfile.ROLE_STUDENT)
        self.assertEqual((user.first_name, user.profile.phone), ('Ali', '0300'))

    def test_change_password(self):
        token = self.register().data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        res = self.client.post(reverse('accounts:change-password'), {'old_password': PASSWORD, 'new_password': 'An0ther!Passw0rd'})
        self.assertEqual(res.status_code, 200)
        self.assertNotEqual(res.data['token'], token)
        self.client.credentials()
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'An0ther!Passw0rd'}).status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.client.get(reverse('accounts:me')).status_code, 401)  # old token revoked


class OrganizerRequestTests(APITestCase):
    def setUp(self):
        self.student = make_user('ali', UserProfile.ROLE_STUDENT)
        self.admin = User.objects.create_superuser('boss', 'boss@uni.edu', PASSWORD)
        self.client.force_authenticate(self.student)

    def test_student_requests_and_admin_approves(self):
        res = self.client.post(reverse('accounts:organizer-requests'), {'society_name': 'CIS Society', 'reason': 'I run events'})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['status'], 'pending')
        listing = self.client.get(reverse('accounts:organizer-requests')).data
        self.assertEqual(len(listing), 1)
        OrganizerRequest.objects.get().approve(self.admin)
        self.student.refresh_from_db()
        self.assertEqual(get_role(self.student), UserProfile.ROLE_ORGANIZER)

    def test_only_one_pending_request(self):
        data = {'society_name': 'CIS Society', 'reason': 'x'}
        self.assertEqual(self.client.post(reverse('accounts:organizer-requests'), data).status_code, 201)
        self.assertEqual(self.client.post(reverse('accounts:organizer-requests'), data).status_code, 400)

    def test_organizer_cannot_request_again(self):
        self.client.force_authenticate(make_user('org', UserProfile.ROLE_ORGANIZER))
        res = self.client.post(reverse('accounts:organizer-requests'), {'society_name': 'S', 'reason': 'x'})
        self.assertEqual(res.status_code, 403)

    def test_rejected_request_leaves_role_unchanged(self):
        self.client.post(reverse('accounts:organizer-requests'), {'society_name': 'S', 'reason': 'x'})
        OrganizerRequest.objects.get().reject(self.admin)
        self.assertEqual(get_role(self.student), UserProfile.ROLE_STUDENT)


class PermissionClassTests(APITestCase):
    """The reusable permission classes other apps (events, registrations) will import."""

    class FakeRequest:
        def __init__(self, user):
            self.user = user

    def setUp(self):
        self.student = make_user('ali', UserProfile.ROLE_STUDENT)
        self.org1 = make_user('org1', UserProfile.ROLE_ORGANIZER)
        self.org2 = make_user('org2', UserProfile.ROLE_ORGANIZER)
        self.admin = User.objects.create_superuser('boss', 'boss@uni.edu', PASSWORD)
        now = timezone.now()
        self.event = Event.objects.create(
            title='Workshop', description='d', venue='Lab', start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=2), capacity=5, organizer=self.org1)

    def has_perm(self, perm_cls, user):
        return perm_cls().has_permission(self.FakeRequest(user), None)

    def test_role_classes(self):
        self.assertTrue(self.has_perm(IsStudent, self.student))
        self.assertFalse(self.has_perm(IsStudent, self.org1))
        self.assertTrue(self.has_perm(IsOrganizer, self.org1))
        self.assertTrue(self.has_perm(IsOrganizer, self.admin))
        self.assertFalse(self.has_perm(IsOrganizer, self.student))

    def test_user_without_profile_has_no_role(self):
        self.assertIsNone(get_role(make_user('noprofile')))

    def test_object_permission_is_scoped_to_own_events(self):
        perm = IsEventOrganizerOrAdmin()
        req = lambda u: self.FakeRequest(u)  # noqa: E731
        self.assertTrue(perm.has_object_permission(req(self.org1), None, self.event))
        self.assertFalse(perm.has_object_permission(req(self.org2), None, self.event))
        self.assertTrue(perm.has_object_permission(req(self.admin), None, self.event))


class EmailVerificationTests(ThrottleSafeTestCase):
    def register(self, username='ali'):
        return self.client.post(reverse('accounts:register'), {
            'username': username, 'email': f'{username}@uni.edu',
            'password': PASSWORD, 'password2': PASSWORD})

    def verify_link(self, user):
        uid, token = make_uid_and_token(user)
        return reverse('accounts:verify-email', args=[uid, token])

    def test_register_sends_email_and_account_starts_inactive(self):
        res = self.register()
        self.assertEqual(res.status_code, 201)
        self.assertNotIn('token', res.data)
        user = User.objects.get(username='ali')
        self.assertFalse(user.is_active)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/api/auth/verify-email/', mail.outbox[0].body)

    def test_cannot_login_before_verifying(self):
        self.register()
        res = self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD})
        self.assertEqual(res.status_code, 400)
        self.assertIn('verify your email', str(res.data).lower())

    def test_wrong_password_on_unverified_account_gives_generic_error(self):
        self.register()
        res = self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'wrong'})
        self.assertIn('Invalid', str(res.data))

    def test_verify_link_activates_then_login_works(self):
        self.register()
        user = User.objects.get(username='ali')
        self.assertEqual(self.client.get(self.verify_link(user)).status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD}).status_code, 200)
        self.assertTrue(AuditLog.objects.filter(user=user, event='email_verified').exists())

    def test_bad_verify_link_rejected(self):
        self.assertEqual(self.client.get(reverse('accounts:verify-email', args=['abc', 'bad-token'])).status_code, 400)

    def test_resend_verification_is_silent_about_unknown_emails(self):
        self.register()
        mail.outbox.clear()
        known = self.client.post(reverse('accounts:resend-verification'), {'email': 'ali@uni.edu'})
        unknown = self.client.post(reverse('accounts:resend-verification'), {'email': 'nobody@uni.edu'})
        self.assertEqual(known.data, unknown.data)
        self.assertEqual(len(mail.outbox), 1)  # only the real one got an email


class PasswordResetTests(ThrottleSafeTestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user('ali', UserProfile.ROLE_STUDENT)

    def test_full_reset_flow(self):
        res = self.client.post(reverse('accounts:password-reset'), {'email': 'ali@uni.edu'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        uid, token = make_uid_and_token(self.user)
        res = self.client.post(reverse('accounts:password-reset-confirm'),
                               {'uid': uid, 'token': token, 'new_password': 'Br4nd!NewPassw0rd'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'Br4nd!NewPassw0rd'}).status_code, 200)
        self.assertEqual(self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD}).status_code, 400)

    def test_unknown_email_gets_same_answer_and_no_email(self):
        known = self.client.post(reverse('accounts:password-reset'), {'email': 'ali@uni.edu'}).data
        mail.outbox.clear()
        unknown = self.client.post(reverse('accounts:password-reset'), {'email': 'ghost@uni.edu'}).data
        self.assertEqual(known, unknown)
        self.assertEqual(len(mail.outbox), 0)

    def test_token_cannot_be_reused(self):
        uid, token = make_uid_and_token(self.user)
        data = {'uid': uid, 'token': token, 'new_password': 'Br4nd!NewPassw0rd'}
        self.assertEqual(self.client.post(reverse('accounts:password-reset-confirm'), data).status_code, 200)
        data['new_password'] = 'Y3t!Another0ne'
        self.assertEqual(self.client.post(reverse('accounts:password-reset-confirm'), data).status_code, 400)

    def test_weak_password_and_bad_token_rejected(self):
        uid, token = make_uid_and_token(self.user)
        self.assertEqual(self.client.post(reverse('accounts:password-reset-confirm'),
                                          {'uid': uid, 'token': token, 'new_password': '123'}).status_code, 400)
        self.assertEqual(self.client.post(reverse('accounts:password-reset-confirm'),
                                          {'uid': uid, 'token': 'nope', 'new_password': 'Br4nd!NewPassw0rd'}).status_code, 400)

    def test_reset_logs_out_existing_tokens(self):
        login = self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD}).data['token']
        uid, token = make_uid_and_token(self.user)
        self.client.post(reverse('accounts:password-reset-confirm'),
                         {'uid': uid, 'token': token, 'new_password': 'Br4nd!NewPassw0rd'})
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {login}')
        self.assertEqual(self.client.get(reverse('accounts:me')).status_code, 401)


@override_settings(REQUIRE_EMAIL_VERIFICATION=False)
class AuditLogTests(ThrottleSafeTestCase):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_superuser('boss', 'boss@uni.edu', PASSWORD)

    def test_events_are_recorded(self):
        self.client.post(reverse('accounts:register'), {'username': 'ali', 'email': 'ali@uni.edu',
                                               'password': PASSWORD, 'password2': PASSWORD})
        self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'wrong'})
        token = self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': PASSWORD}).data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.client.post(reverse('accounts:logout'))
        events = set(AuditLog.objects.values_list('event', flat=True))
        self.assertTrue({'register', 'login_failed', 'login_success', 'logout'} <= events)

    def test_failed_login_never_stores_the_password(self):
        self.client.post(reverse('accounts:login'), {'login': 'ali', 'password': 'SuperSecret123!'})
        for row in AuditLog.objects.all():
            self.assertNotIn('SuperSecret123!', row.detail)

    def test_role_change_is_logged(self):
        student = make_user('ali', UserProfile.ROLE_STUDENT)
        req = OrganizerRequest.objects.create(user=student, society_name='CIS Society', reason='x')
        req.approve(self.admin)
        self.assertTrue(AuditLog.objects.filter(user=student, event='role_changed').exists())

    def test_only_admins_can_read_the_audit_log(self):
        self.client.force_authenticate(make_user('ali', UserProfile.ROLE_STUDENT))
        self.assertEqual(self.client.get(reverse('accounts:audit-log')).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(reverse('accounts:audit-log')).status_code, 200)

    def test_audit_log_filter(self):
        self.client.post(reverse('accounts:login'), {'login': 'ghost', 'password': 'x'})
        self.client.force_authenticate(self.admin)
        res = self.client.get(reverse('accounts:audit-log') + '?event=login_failed')
        self.assertEqual(len(res.data), 1)
        self.assertEqual(self.client.get(reverse('accounts:audit-log') + '?event=logout').data, [])
