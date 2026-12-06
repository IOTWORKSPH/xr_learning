from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase


class HealthTests(TestCase):
    def test_health_checks_database(self):
        response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_database_failure_returns_unavailable_without_details(self):
        with patch('config.health.connection.cursor', side_effect=DatabaseError('private database details')):
            response = self.client.get('/health/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})

    def test_health_is_read_only(self):
        self.assertEqual(self.client.post('/health/').status_code, 405)
