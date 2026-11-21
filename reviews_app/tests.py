from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from reviews_app.models import Review


class ReviewApiBaseTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.customer = self.create_user("customer", "customer")
        self.other_customer = self.create_user("othercustomer", "customer")
        self.business = self.create_user("business", "business")
        self.other_business = self.create_user("otherbusiness", "business")
        self.url = "/api/reviews/"

    def create_user(self, username, user_type):
        return get_user_model().objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="safe-password",
            type=user_type,
        )

    def create_review(self, reviewer, business, rating=4, days_ago=0):
        review = Review.objects.create(
            business_user=business,
            reviewer=reviewer,
            rating=rating,
            description="Sehr professioneller Service.",
        )
        updated_at = timezone.now() - timedelta(days=days_ago)
        Review.objects.filter(pk=review.pk).update(updated_at=updated_at)
        return review


class ReviewListApiTests(ReviewApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.old_review = self.create_review(
            self.customer, self.business, rating=3, days_ago=5)
        self.mid_review = self.create_review(
            self.other_customer, self.business, rating=5, days_ago=3)
        self.new_review = self.create_review(
            self.customer, self.other_business, rating=4, days_ago=1)
        self.client.force_authenticate(user=self.customer)

    def review_ids(self, response):
        return [review["id"] for review in response.data]

    def test_list_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_business_user_can_read_reviews(self):
        self.client.force_authenticate(user=self.business)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 3)

    def test_list_returns_documented_fields(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data[0]), {
            "id", "business_user", "reviewer", "rating",
            "description", "created_at", "updated_at",
        })

    def test_list_returns_plain_list_without_pagination(self):
        response = self.client.get(self.url)

        self.assertIsInstance(response.data, list)

    def test_list_values_use_user_ids(self):
        response = self.client.get(self.url, {"reviewer_id": self.customer.id,
                                              "business_user_id": self.other_business.id})

        review = response.data[0]
        self.assertEqual(review["business_user"], self.other_business.id)
        self.assertEqual(review["reviewer"], self.customer.id)
        self.assertEqual(review["rating"], 4)

    def test_default_ordering_is_newest_updated_first(self):
        response = self.client.get(self.url)

        self.assertEqual(self.review_ids(response), [
            self.new_review.id, self.mid_review.id, self.old_review.id])

    def test_filter_by_business_user_id(self):
        response = self.client.get(
            self.url, {"business_user_id": self.business.id})

        self.assertEqual(self.review_ids(response), [
            self.mid_review.id, self.old_review.id])

    def test_filter_by_reviewer_id(self):
        response = self.client.get(
            self.url, {"reviewer_id": self.other_customer.id})

        self.assertEqual(self.review_ids(response), [self.mid_review.id])

    def test_filter_by_both_ids_combined(self):
        response = self.client.get(self.url, {
            "business_user_id": self.business.id,
            "reviewer_id": self.customer.id,
        })

        self.assertEqual(self.review_ids(response), [self.old_review.id])

    def test_filter_without_match_returns_empty_list(self):
        response = self.client.get(self.url, {"business_user_id": 99999})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_ordering_by_rating_ascending(self):
        response = self.client.get(self.url, {"ordering": "rating"})

        self.assertEqual(self.review_ids(response), [
            self.old_review.id, self.new_review.id, self.mid_review.id])

    def test_ordering_by_rating_descending(self):
        response = self.client.get(self.url, {"ordering": "-rating"})

        self.assertEqual(self.review_ids(response), [
            self.mid_review.id, self.new_review.id, self.old_review.id])

    def test_ordering_by_updated_at_ascending(self):
        response = self.client.get(self.url, {"ordering": "updated_at"})

        self.assertEqual(self.review_ids(response), [
            self.old_review.id, self.mid_review.id, self.new_review.id])

    def test_ordering_by_updated_at_descending(self):
        response = self.client.get(self.url, {"ordering": "-updated_at"})

        self.assertEqual(self.review_ids(response), [
            self.new_review.id, self.mid_review.id, self.old_review.id])

    def test_filter_and_ordering_can_be_combined(self):
        response = self.client.get(self.url, {
            "business_user_id": self.business.id,
            "ordering": "-rating",
        })

        self.assertEqual(self.review_ids(response), [
            self.mid_review.id, self.old_review.id])

    def test_invalid_business_user_id_returns_400(self):
        response = self.client.get(self.url, {"business_user_id": "abc"})

        self.assertEqual(response.status_code, 400)

    def test_invalid_reviewer_id_returns_400(self):
        response = self.client.get(self.url, {"reviewer_id": "abc"})

        self.assertEqual(response.status_code, 400)

    def test_invalid_ordering_returns_400(self):
        response = self.client.get(self.url, {"ordering": "foo"})

        self.assertEqual(response.status_code, 400)
