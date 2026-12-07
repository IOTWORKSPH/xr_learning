from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.test import TestCase


class AccountFlowTests(TestCase):
    def test_registration_then_role_selection(self):
        response = self.client.post('/accounts/signup/', {
            'email': 'learner@example.com', 'password1': 'A-strong-password-572!',
            'password2': 'A-strong-password-572!',
        })
        self.assertRedirects(response, '/welcome/')
        user = get_user_model().objects.get(email='learner@example.com')
        self.assertFalse(user.is_staff)
        self.assertEqual(user.role, '')
        self.assertRedirects(self.client.get('/dashboard/'), '/welcome/')
        self.assertContains(self.client.get('/welcome/'), 'Student &amp; Teacher')
        response = self.client.post('/welcome/', {'role': 'both'})
        self.assertRedirects(response, '/dashboard/', fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertEqual(user.role, 'both')
        self.assertContains(self.client.get('/dashboard/', follow=True), 'YOUR TEACHING STUDIO')
        self.assertNotContains(self.client.get('/dashboard/', follow=True), 'YOUR STUDENT WORKSPACE')
        self.client.post('/accounts/logout/')
        response = self.client.post('/accounts/login/', {'login': user.email, 'password': 'A-strong-password-572!'})
        self.assertRedirects(response, '/welcome/', fetch_redirect_response=False)
        self.assertContains(self.client.get('/welcome/', follow=True), 'YOUR TEACHING STUDIO')

    def test_invalid_registration_and_duplicate_email(self):
        self.assertEqual(self.client.post('/accounts/signup/', {'email': 'bad', 'password1': '123', 'password2': '456'}).status_code, 200)
        self.assertEqual(get_user_model().objects.count(), 0)
        user = get_user_model().objects.create_user(username='existing', email='used@example.com', password='A-strong-password-572!')
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        self.client.post('/accounts/signup/', {'email': 'USED@example.com', 'password1': 'A-strong-password-572!', 'password2': 'A-strong-password-572!'})
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_role_validation_and_access(self):
        self.assertEqual(self.client.get('/welcome/').status_code, 302)
        self.assertEqual(self.client.get('/dashboard/').status_code, 302)
        user = get_user_model().objects.create_user(username='student', email='student@example.com', role='student')
        self.client.force_login(user)
        for role in ['', 'admin', 'staff']:
            self.assertEqual(self.client.post('/welcome/', {'role': role}).status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.role, 'student')
        self.assertFalse(user.is_staff)
        self.assertNotContains(self.client.get('/dashboard/', follow=True), 'YOUR TEACHING STUDIO')

    def test_google_button_without_credentials(self):
        with self.settings(GOOGLE_OAUTH_ENABLED=False):
            self.assertContains(self.client.get('/'), 'Google sign-in will be available soon.')

    def test_google_start_requires_post(self):
        provider = {'google': {'APP': {'client_id': 'test-client', 'secret': 'test-secret', 'key': ''}}}
        with self.settings(GOOGLE_OAUTH_ENABLED=True, SOCIALACCOUNT_PROVIDERS=provider):
            self.assertContains(self.client.get('/'), 'action="/accounts/google/login/"')
            response = self.client.post('/accounts/google/login/')
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith('https://accounts.google.com/'))
            self.assertIn('state=', response.url)
