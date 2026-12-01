from unittest import mock

from django.test import TestCase


class HealthEndpointTests(TestCase):
    def test_liveness_needs_no_authentication(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_readiness_reports_database_and_cache(self):
        response = self.client.get("/readyz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["checks"], {"database": "ok", "cache": "ok"})

    def test_readiness_returns_503_when_cache_is_down(self):
        with mock.patch("config.health.cache.set", side_effect=ConnectionError):
            response = self.client.get("/readyz/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["checks"]["cache"], "unavailable")

    def test_probes_are_get_only(self):
        self.assertEqual(self.client.post("/healthz/").status_code, 405)
