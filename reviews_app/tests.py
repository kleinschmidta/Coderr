from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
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
        response = self.client.get(self.url, {
            "reviewer_id": self.customer.id,
            "business_user_id": self.other_business.id,
        })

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


class ReviewCreateApiTests(ReviewApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(user=self.customer)
        self.payload = {
            "business_user": self.business.id,
            "rating": 4,
            "description": "Alles war toll!",
        }

    def test_no_authentication_returns_401(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 401)

    def test_business_user_cannot_create_review(self):
        self.client.force_authenticate(user=self.other_business)

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 403)

    def test_customer_creates_review(self):
        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Review.objects.count(), 1)

    def test_reviewer_is_set_from_logged_in_user(self):
        self.payload["reviewer"] = self.other_customer.id

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.data["reviewer"], self.customer.id)

    def test_response_has_documented_fields(self):
        response = self.client.post(self.url, self.payload)

        self.assertEqual(set(response.data), {
            "id", "business_user", "reviewer", "rating",
            "description", "created_at", "updated_at",
        })

    def test_description_is_optional(self):
        del self.payload["description"]

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 201)

    def test_rating_below_one_returns_400(self):
        self.payload["rating"] = 0

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_rating_above_five_returns_400(self):
        self.payload["rating"] = 6

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_missing_rating_returns_400(self):
        del self.payload["rating"]

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_missing_business_user_returns_400(self):
        del self.payload["business_user"]

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_unknown_business_user_returns_400(self):
        self.payload["business_user"] = 99999

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_customer_as_business_user_returns_400(self):
        self.payload["business_user"] = self.other_customer.id

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)

    def test_second_review_for_same_business_returns_400(self):
        self.create_review(self.customer, self.business)

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Review.objects.count(), 1)

    def test_other_customer_can_review_same_business(self):
        self.create_review(self.other_customer, self.business)

        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, 201)


class ReviewUpdateApiTests(ReviewApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.review = self.create_review(self.customer, self.business)
        self.detail_url = f"{self.url}{self.review.id}/"
        self.client.force_authenticate(user=self.customer)

    def test_no_authentication_returns_401(self):
        self.client.force_authenticate(user=None)

        response = self.client.patch(self.detail_url, {"rating": 5})

        self.assertEqual(response.status_code, 401)

    def test_other_customer_cannot_update_review(self):
        self.client.force_authenticate(user=self.other_customer)

        response = self.client.patch(self.detail_url, {"rating": 5})

        self.assertEqual(response.status_code, 403)

    def test_business_user_cannot_update_review(self):
        self.client.force_authenticate(user=self.business)

        response = self.client.patch(self.detail_url, {"rating": 5})

        self.assertEqual(response.status_code, 403)

    def test_creator_updates_rating_and_description(self):
        response = self.client.patch(self.detail_url, {
            "rating": 5, "description": "Noch besser als erwartet!"})

        self.assertEqual(response.status_code, 200)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 5)
        self.assertEqual(self.review.description, "Noch besser als erwartet!")

    def test_partial_update_keeps_other_field(self):
        response = self.client.patch(self.detail_url, {"rating": 2})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["description"], "Sehr professioneller Service.")

    def test_response_has_documented_fields(self):
        response = self.client.patch(self.detail_url, {"rating": 5})

        self.assertEqual(set(response.data), {
            "id", "business_user", "reviewer", "rating",
            "description", "created_at", "updated_at",
        })

    def test_invalid_rating_returns_400(self):
        response = self.client.patch(self.detail_url, {"rating": 6})

        self.assertEqual(response.status_code, 400)

    def test_business_user_field_cannot_be_changed(self):
        response = self.client.patch(
            self.detail_url, {"business_user": self.other_business.id})

        self.assertEqual(response.status_code, 400)

    def test_reviewer_field_cannot_be_changed(self):
        response = self.client.patch(
            self.detail_url, {"reviewer": self.other_customer.id})

        self.assertEqual(response.status_code, 400)

    def test_unknown_id_returns_404(self):
        response = self.client.patch(f"{self.url}99999/", {"rating": 5})

        self.assertEqual(response.status_code, 404)


class ReviewDeleteApiTests(ReviewApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.review = self.create_review(self.customer, self.business)
        self.detail_url = f"{self.url}{self.review.id}/"
        self.client.force_authenticate(user=self.customer)

    def test_no_authentication_returns_401(self):
        self.client.force_authenticate(user=None)

        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, 401)

    def test_other_customer_cannot_delete_review(self):
        self.client.force_authenticate(user=self.other_customer)

        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_creator_deletes_review(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Review.objects.filter(pk=self.review.pk).exists())

    def test_unknown_id_returns_404(self):
        response = self.client.delete(f"{self.url}99999/")

        self.assertEqual(response.status_code, 404)


class ReviewAdminTests(ReviewApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = get_user_model().objects.create_superuser(
            username="admin", email="admin@example.com",
            password="safe-password", type="business")
        self.review = self.create_review(self.customer, self.business)
        self.client.force_login(self.admin)

    def test_changelist_is_reachable(self):
        response = self.client.get(
            reverse("admin:reviews_app_review_changelist"))

        self.assertEqual(response.status_code, 200)

    def test_changelist_can_be_filtered_by_rating(self):
        response = self.client.get(
            reverse("admin:reviews_app_review_changelist"),
            {"rating__exact": "4"})

        self.assertEqual(response.status_code, 200)

    def test_add_page_is_reachable(self):
        response = self.client.get(reverse("admin:reviews_app_review_add"))

        self.assertEqual(response.status_code, 200)

    def test_change_page_is_reachable(self):
        response = self.client.get(reverse(
            "admin:reviews_app_review_change", args=[self.review.pk]))

        self.assertEqual(response.status_code, 200)


class ReviewModelTests(ReviewApiBaseTestCase):
    def test_reviews_are_ordered_newest_updated_first(self):
        old = self.create_review(self.customer, self.business, days_ago=3)
        new = self.create_review(
            self.other_customer, self.business, days_ago=1)

        self.assertEqual(list(Review.objects.all()), [new, old])

    def test_str_contains_rating_and_user_ids(self):
        review = self.create_review(self.customer, self.business, rating=4)

        self.assertEqual(
            str(review),
            f"Review 4/5 for {self.business.id} by {self.customer.id}")

    def test_verbose_names(self):
        self.assertEqual(Review._meta.verbose_name, "review")
        self.assertEqual(Review._meta.verbose_name_plural, "reviews")
