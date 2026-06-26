from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from api.models import Product


class ProductSearchTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="searchuser", password="password123")
        self.client.force_authenticate(user=self.user)
        self.search_url = reverse('product_search')

        Product.objects.create(
            id=1,
            product_name="iPhone 15 Pro",
            product_description="Flagship smartphone device",
            category="Smartphones",
            tags=["5g", "camera", "mobile"]
        )
        Product.objects.create(
            id=2,
            product_name="Anker USB-C Charger",
            product_description="Fast charging block",
            category="Chargers",
            tags=["fast-charging", "smartphone"]
        )
        Product.objects.create(
            id=3,
            product_name="Pro Premium Leather Case",
            product_description="Elegant sleek case",
            category="Back Covers",
            tags=["leather", "protection"]
        )

    def test_relevance_ranking_tiers(self):
        response = self.client.get(self.search_url, {'q': 'smartphone'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']

        self.assertTrue(len(results) >= 2)
        self.assertEqual(results[0]['category'], "Smartphones")
        self.assertEqual(results[0]['rank_reason'], "Category match")

        self.assertEqual(results[1]['category'], "Chargers")
        self.assertEqual(results[1]['rank_reason'], "Tag match (smartphone)")

    def test_tier_three_matching(self):
        response = self.client.get(self.search_url, {'q': 'pro'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']

        self.assertEqual(results[0]['rank_reason'], "Name or description match")

    def test_fuzzy_matching(self):
        response = self.client.get(self.search_url, {'q': 'smartphne'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']

        self.assertTrue(len(results) >= 2)
        self.assertEqual(results[0]['category'], "Smartphones")
        self.assertIn("Fuzzy Category match", results[0]['rank_reason'])