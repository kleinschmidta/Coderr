from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from offers_app.models import Offer
from reviews_app.models import Review


class BaseInfoApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/api/base-info/"
        self.business = self.create_user("business", "business")
        self.other_business = self.create_user("otherbusiness", "business")
        self.customer = self.create_user("customer", "customer")

    def create_user(self, username, user_type):
        return get_user_model().objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="safe-password",
            type=user_type,
        )

    def create_reviews(self, *ratings):
        for rating in ratings:
            username = f"reviewer{Review.objects.count()}"
            reviewer = self.create_user(username, "customer")
            Review.objects.create(
                business_user=self.business, reviewer=reviewer, rating=rating)

    def create_offer(self, user):
        return Offer.objects.create(user=user, title="Grafikdesign")

    def test_no_authentication_required(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_invalid_token_does_not_cause_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token invalid")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_response_has_documented_fields(self):
        response = self.client.get(self.url)

        self.assertEqual(set(response.data), {
            "review_count", "average_rating",
            "business_profile_count", "offer_count",
        })

    def test_without_reviews_average_rating_is_zero(self):
        response = self.client.get(self.url)

        self.assertEqual(response.data["review_count"], 0)
        self.assertEqual(response.data["average_rating"], 0.0)

    def test_without_offers_offer_count_is_zero(self):
        response = self.client.get(self.url)

        self.assertEqual(response.data["offer_count"], 0)

    def test_review_count_counts_all_reviews(self):
        self.create_reviews(4, 5, 3)

        response = self.client.get(self.url)

        self.assertEqual(response.data["review_count"], 3)

    def test_offer_count_counts_all_offers(self):
        self.create_offer(self.business)
        self.create_offer(self.other_business)

        response = self.client.get(self.url)

        self.assertEqual(response.data["offer_count"], 2)

    def test_business_profile_count_ignores_customers(self):
        response = self.client.get(self.url)

        self.assertEqual(response.data["business_profile_count"], 2)

    def test_average_rating_is_calculated(self):
        self.create_reviews(4, 5)

        response = self.client.get(self.url)

        self.assertEqual(response.data["average_rating"], 4.5)

    def test_average_rating_is_rounded_to_one_decimal(self):
        self.create_reviews(5, 4, 4)

        response = self.client.get(self.url)

        self.assertEqual(response.data["average_rating"], 4.3)

    def test_average_rating_rounds_half_up(self):
        self.create_reviews(4, 4, 4, 5)

        response = self.client.get(self.url)

        self.assertEqual(response.data["average_rating"], 4.3)

    def test_average_rating_is_a_number(self):
        self.create_reviews(4, 5)

        response = self.client.get(self.url)

        self.assertIsInstance(response.data["average_rating"], float)
