from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from offers_app.models import Offer, OfferDetail


class OfferApiBaseTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        user_model = get_user_model()

        self.business_user = user_model.objects.create_user(
            username="businessuser",
            email="business@example.com",
            password="safe-password",
            type="business",
        )
        self.customer_user = user_model.objects.create_user(
            username="customeruser",
            email="customer@example.com",
            password="safe-password",
            type="customer",
        )

        self.client.force_authenticate(user=self.business_user)
        self.url = "/api/offers/"
        self.payload = {
            "title": "Grafikdesign-Paket",
            "image": None,
            "description": "Ein umfassendes Grafikdesign-Paket.",
            "details": [
                {
                    "title": "Basic Design",
                    "revisions": 2,
                    "delivery_time_in_days": 5,
                    "price": 100,
                    "features": ["Logo Design"],
                    "offer_type": "basic",
                },
                {
                    "title": "Standard Design",
                    "revisions": 5,
                    "delivery_time_in_days": 7,
                    "price": 200,
                    "features": ["Logo Design", "Visitenkarte"],
                    "offer_type": "standard",
                },
                {
                    "title": "Premium Design",
                    "revisions": 10,
                    "delivery_time_in_days": 10,
                    "price": 500,
                    "features": ["Logo Design", "Visitenkarte", "Flyer"],
                    "offer_type": "premium",
                },
            ],
        }


class OfferCreationApiTests(OfferApiBaseTestCase):
    def test_business_user_creates_offer_with_three_details(self):
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["title"], "Grafikdesign-Paket")
        self.assertEqual(len(response.data["details"]), 3)
        self.assertCountEqual(
            [detail["offer_type"] for detail in response.data["details"]],
            ["basic", "standard", "premium"],
        )

    def test_offer_creation_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 401)

    def test_only_business_users_can_create_offers(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 403)

    def test_offer_requires_exactly_three_details(self):
        self.payload["details"] = self.payload["details"][:2]

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, 400)


class OfferListApiTests(OfferApiBaseTestCase):
    def test_business_user_can_list_offers(self):
        self.client.post(self.url, self.payload, format="json")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["title"], "Grafikdesign-Paket")
        self.assertEqual(len(response.data["results"][0]["details"]), 3)

    def test_offer_list_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_offer_list_supports_filters_and_pagination(self):
        other_business_user = self.business_user.__class__.objects.create_user(
            username="otherbusiness",
            email="other@example.com",
            password="safe-password",
            type="business",
        )

        offer_a = Offer.objects.create(
            user=self.business_user,
            title="Logo Package",
            image=None,
            description="Brand identity design package.",
        )
        offer_b = Offer.objects.create(
            user=other_business_user,
            title="Website Package",
            image=None,
            description="Full website package.",
        )

        for offer, title, price, delivery_days in [
            (offer_a, "Starter", 250, 5),
            (offer_b, "Pro", 300, 10),
        ]:
            for offer_type in ("basic", "standard", "premium"):
                OfferDetail.objects.create(
                    offer=offer,
                    title=title,
                    revisions=2,
                    delivery_time_in_days=delivery_days,
                    price=price,
                    features=["Feature"],
                    offer_type=offer_type,
                )

        response = self.client.get(
            self.url,
            {
                "creator_id": self.business_user.id,
                "min_price": 200,
                "search": "Logo",
                "page_size": 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["title"], "Logo Package")
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)

    def test_offer_list_rejects_invalid_query_parameters(self):
        response = self.client.get(
            self.url,
            {
                "creator_id": "not-an-int",
                "min_price": "abc",
                "max_delivery_time": "-1",
            },
        )

        self.assertEqual(response.status_code, 400)


class OfferListQueryApiTests(OfferApiBaseTestCase):
    def create_offer(self, title, prices, days=(5, 7, 10), **extra):
        days_ago = extra.pop("days_ago", 0)
        offer = Offer.objects.create(
            user=extra.pop("user", self.business_user), title=title, **extra)
        for offer_type, price, delivery in zip(
                ("basic", "standard", "premium"), prices, days):
            OfferDetail.objects.create(
                offer=offer, title=offer_type, revisions=1,
                delivery_time_in_days=delivery, price=price,
                features=[], offer_type=offer_type)
        Offer.objects.filter(pk=offer.pk).update(
            updated_at=timezone.now() - timedelta(days=days_ago))
        return offer

    def titles(self, response):
        return [offer["title"] for offer in response.data["results"]]

    def create_three_offers(self):
        self.create_offer("Mid", (200, 250, 300), days_ago=2)
        self.create_offer("Cheap", (100, 150, 400), days_ago=1)
        self.create_offer("Expensive", (300, 350, 500), days_ago=3)

    def test_customer_can_list_offers(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_default_ordering_is_newest_updated_first(self):
        self.create_three_offers()

        response = self.client.get(self.url)

        self.assertEqual(self.titles(response), ["Cheap", "Mid", "Expensive"])

    def test_blank_ordering_uses_default_ordering(self):
        self.create_three_offers()

        response = self.client.get(self.url, {"ordering": ""})

        self.assertEqual(self.titles(response), ["Cheap", "Mid", "Expensive"])

    def test_ordering_by_updated_at_ascending(self):
        self.create_three_offers()

        response = self.client.get(self.url, {"ordering": "updated_at"})

        self.assertEqual(self.titles(response), ["Expensive", "Mid", "Cheap"])

    def test_ordering_by_min_price_ascending(self):
        self.create_three_offers()

        response = self.client.get(self.url, {"ordering": "min_price"})

        self.assertEqual(self.titles(response), ["Cheap", "Mid", "Expensive"])

    def test_ordering_by_min_price_descending(self):
        self.create_three_offers()

        response = self.client.get(self.url, {"ordering": "-min_price"})

        self.assertEqual(self.titles(response), ["Expensive", "Mid", "Cheap"])

    def test_filter_by_creator_id(self):
        other = get_user_model().objects.create_user(
            username="other", password="safe-password", type="business")
        self.create_offer("Mine", (100, 200, 300))
        self.create_offer("Foreign", (100, 200, 300), user=other)

        response = self.client.get(self.url, {"creator_id": other.id})

        self.assertEqual(self.titles(response), ["Foreign"])

    def test_filter_by_min_price(self):
        self.create_offer("Cheap", (50, 80, 90))
        self.create_offer("Expensive", (100, 200, 300))

        response = self.client.get(self.url, {"min_price": 150})

        self.assertEqual(self.titles(response), ["Expensive"])

    def test_filter_by_max_delivery_time(self):
        self.create_offer("Fast", (100, 200, 300), days=(3, 5, 7))
        self.create_offer("Slow", (100, 200, 300), days=(10, 12, 14))

        response = self.client.get(self.url, {"max_delivery_time": 5})

        self.assertEqual(self.titles(response), ["Fast"])

    def test_search_matches_description(self):
        self.create_offer("A", (1, 2, 3), description="Modern website")
        self.create_offer("B", (1, 2, 3), description="Logo design")

        response = self.client.get(self.url, {"search": "website"})

        self.assertEqual(self.titles(response), ["A"])

    def test_search_is_case_insensitive(self):
        self.create_offer("Website Package", (1, 2, 3))

        response = self.client.get(self.url, {"search": "WEBSITE"})

        self.assertEqual(self.titles(response), ["Website Package"])

    def test_offer_with_several_matching_details_appears_once(self):
        self.create_offer("Only", (100, 200, 300), days=(1, 2, 3))

        response = self.client.get(
            self.url, {"min_price": 0, "max_delivery_time": 10})

        self.assertEqual(response.data["count"], 1)
        self.assertEqual(self.titles(response), ["Only"])

    def test_default_page_size_is_ten(self):
        for number in range(12):
            self.create_offer(f"Offer {number}", (1, 2, 3))

        response = self.client.get(self.url)

        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["next"])

    def test_page_size_parameter_changes_page_size(self):
        self.create_three_offers()

        response = self.client.get(self.url, {"page_size": 2, "page": 2})

        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 1)

    def test_page_size_zero_returns_400(self):
        response = self.client.get(self.url, {"page_size": 0})

        self.assertEqual(response.status_code, 400)

    def test_invalid_ordering_returns_400(self):
        response = self.client.get(self.url, {"ordering": "title"})

        self.assertEqual(response.status_code, 400)

    def test_list_entry_has_documented_fields(self):
        self.create_offer("Only", (100, 200, 300))

        response = self.client.get(self.url)

        self.assertEqual(set(response.data["results"][0]), {
            "id", "user", "title", "image", "description", "created_at",
            "updated_at", "details", "min_price", "min_delivery_time",
            "user_details",
        })


class OfferModelTests(OfferApiBaseTestCase):
    def create_offer(self, title, days_ago):
        offer = Offer.objects.create(user=self.business_user, title=title)
        Offer.objects.filter(pk=offer.pk).update(
            updated_at=timezone.now() - timedelta(days=days_ago))
        return offer

    def create_detail(self, offer, offer_type):
        return OfferDetail.objects.create(
            offer=offer, title=offer_type, revisions=1,
            delivery_time_in_days=5, price=100, features=[],
            offer_type=offer_type)

    def test_offers_are_ordered_newest_updated_first(self):
        old = self.create_offer("Old", days_ago=3)
        new = self.create_offer("New", days_ago=1)

        self.assertEqual(list(Offer.objects.all()), [new, old])

    def test_offer_details_are_ordered_by_id(self):
        offer = self.create_offer("Offer", days_ago=0)
        details = [self.create_detail(offer, offer_type)
                   for offer_type in ("basic", "standard", "premium")]

        self.assertEqual(list(OfferDetail.objects.all()), details)

    def test_offer_detail_str_contains_offer_title_and_type(self):
        offer = self.create_offer("Grafikdesign", days_ago=0)
        detail = self.create_detail(offer, "basic")

        self.assertEqual(str(detail), "Grafikdesign (Basic)")

    def test_offer_str_returns_title(self):
        offer = self.create_offer("Grafikdesign", days_ago=0)

        self.assertEqual(str(offer), "Grafikdesign")

    def test_verbose_names(self):
        self.assertEqual(Offer._meta.verbose_name, "offer")
        self.assertEqual(Offer._meta.verbose_name_plural, "offers")
        self.assertEqual(OfferDetail._meta.verbose_name, "offer detail")
        self.assertEqual(
            OfferDetail._meta.verbose_name_plural, "offer details")


class OfferSingleApiBaseTestCase(OfferApiBaseTestCase):
    def setUp(self):
        super().setUp()
        created = self.client.post(self.url, self.payload, format="json").data
        self.offer_id = created["id"]
        self.detail_ids = {
            detail["offer_type"]: detail["id"]
            for detail in created["details"]
        }
        self.single_url = f"{self.url}{self.offer_id}/"
        self.missing_url = f"{self.url}{self.offer_id + 1}/"


class OfferRetrieveApiTests(OfferSingleApiBaseTestCase):
    def test_authenticated_user_retrieves_offer(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.get(self.single_url)

        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            response.data.keys(),
            [
                "id",
                "user",
                "title",
                "image",
                "description",
                "created_at",
                "updated_at",
                "details",
                "min_price",
                "min_delivery_time",
            ],
        )
        self.assertEqual(response.data["id"], self.offer_id)
        self.assertEqual(response.data["user"], self.business_user.id)
        self.assertEqual(response.data["min_price"], 100)
        self.assertEqual(response.data["min_delivery_time"], 5)

    def test_offer_details_contain_absolute_urls(self):
        response = self.client.get(self.single_url)

        self.assertCountEqual(
            response.data["details"],
            [
                {
                    "id": detail_id,
                    "url": f"http://testserver/api/offerdetails/{detail_id}/",
                }
                for detail_id in self.detail_ids.values()
            ],
        )

    def test_retrieve_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.single_url)

        self.assertEqual(response.status_code, 401)

    def test_retrieve_unknown_offer_returns_404(self):
        response = self.client.get(self.missing_url)

        self.assertEqual(response.status_code, 404)


class OfferUpdateApiTests(OfferSingleApiBaseTestCase):
    def test_owner_updates_only_given_fields(self):
        response = self.client.patch(
            self.single_url, {"title": "Updated"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Updated")
        self.assertEqual(
            response.data["description"], self.payload["description"])
        self.assertEqual(len(response.data["details"]), 3)

    def test_update_response_contains_documented_fields(self):
        response = self.client.patch(
            self.single_url, {"title": "Updated"}, format="json")

        self.assertCountEqual(
            response.data.keys(),
            ["id", "title", "image", "description", "details"],
        )
        self.assertEqual(
            response.data["details"][0]["id"], self.detail_ids["basic"])
        self.assertIn("features", response.data["details"][0])

    def test_owner_updates_single_detail_by_offer_type(self):
        changes = {
            "title": "Basic Updated", "price": 120, "offer_type": "basic"}

        response = self.client.patch(
            self.single_url, {"details": [changes]}, format="json")

        self.assertEqual(response.status_code, 200)
        details = {
            detail["offer_type"]: detail for detail in response.data["details"]
        }
        self.assertEqual(details["basic"]["id"], self.detail_ids["basic"])
        self.assertEqual(details["basic"]["title"], "Basic Updated")
        self.assertEqual(float(details["basic"]["price"]), 120)
        self.assertEqual(details["basic"]["revisions"], 2)
        self.assertEqual(details["standard"]["title"], "Standard Design")

    def test_detail_price_is_rendered_as_number(self):
        changes = {"price": 120, "offer_type": "basic"}

        response = self.client.patch(
            self.single_url, {"details": [changes]}, format="json")

        self.assertEqual(response.json()["details"][0]["price"], 120)

    def test_update_never_creates_or_removes_details(self):
        self.client.patch(
            self.single_url,
            {"details": [{"price": 120, "offer_type": "premium"}]},
            format="json",
        )

        self.assertCountEqual(
            OfferDetail.objects.filter(
                offer_id=self.offer_id).values_list("id", flat=True),
            self.detail_ids.values(),
        )

    def test_detail_without_offer_type_is_rejected(self):
        body = {"title": "Updated", "details": [{"price": 120}]}

        response = self.client.patch(self.single_url, body, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            Offer.objects.get(id=self.offer_id).title, self.payload["title"])

    def test_duplicate_offer_type_is_rejected(self):
        details = [
            {"price": 120, "offer_type": "basic"},
            {"price": 130, "offer_type": "basic"},
        ]

        response = self.client.patch(
            self.single_url, {"details": details}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_offer_type_missing_on_offer_is_rejected(self):
        OfferDetail.objects.filter(id=self.detail_ids["premium"]).delete()
        body = {"details": [{"price": 120, "offer_type": "premium"}]}

        response = self.client.patch(self.single_url, body, format="json")

        self.assertEqual(response.status_code, 400)

    def test_invalid_field_value_is_rejected(self):
        body = {"details": [{"price": "abc", "offer_type": "basic"}]}

        response = self.client.patch(self.single_url, body, format="json")

        self.assertEqual(response.status_code, 400)

    def test_update_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.patch(
            self.single_url, {"title": "Updated"}, format="json")

        self.assertEqual(response.status_code, 401)

    def test_only_owner_can_update_offer(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.patch(
            self.single_url, {"title": "Updated"}, format="json")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            Offer.objects.get(id=self.offer_id).title, self.payload["title"])

    def test_update_unknown_offer_returns_404(self):
        response = self.client.patch(
            self.missing_url, {"title": "Updated"}, format="json")

        self.assertEqual(response.status_code, 404)

    def test_put_is_not_allowed(self):
        response = self.client.put(
            self.single_url, self.payload, format="json")

        self.assertEqual(response.status_code, 405)


class OfferDeleteApiTests(OfferSingleApiBaseTestCase):
    def test_owner_deletes_offer_with_details(self):
        response = self.client.delete(self.single_url)

        self.assertEqual(response.status_code, 204)
        self.assertIsNone(response.data)
        self.assertFalse(Offer.objects.filter(id=self.offer_id).exists())
        self.assertFalse(
            OfferDetail.objects.filter(offer_id=self.offer_id).exists())

    def test_delete_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.delete(self.single_url)

        self.assertEqual(response.status_code, 401)

    def test_only_owner_can_delete_offer(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.delete(self.single_url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Offer.objects.filter(id=self.offer_id).exists())

    def test_delete_unknown_offer_returns_404(self):
        response = self.client.delete(self.missing_url)

        self.assertEqual(response.status_code, 404)


class OfferDetailRetrieveApiTests(OfferSingleApiBaseTestCase):
    def setUp(self):
        super().setUp()
        self.detail_url = f"/api/offerdetails/{self.detail_ids['basic']}/"
        missing_id = max(self.detail_ids.values()) + 1
        self.missing_detail_url = f"/api/offerdetails/{missing_id}/"

    def test_authenticated_user_retrieves_offer_detail(self):
        self.client.force_authenticate(user=self.customer_user)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                "id": self.detail_ids["basic"],
                "title": "Basic Design",
                "revisions": 2,
                "delivery_time_in_days": 5,
                "price": 100,
                "features": ["Logo Design"],
                "offer_type": "basic",
            },
        )

    def test_retrieve_detail_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 401)

    def test_retrieve_unknown_detail_returns_404(self):
        response = self.client.get(self.missing_detail_url)

        self.assertEqual(response.status_code, 404)

    def test_detail_endpoint_is_read_only(self):
        methods = (self.client.patch, self.client.delete, self.client.post)
        for method in methods:
            response = method(self.detail_url, {}, format="json")

            self.assertEqual(response.status_code, 405)


class OfferAdminTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="admin", email="admin@example.com",
            password="safe-password", type="business")
        self.offer = Offer.objects.create(
            user=self.admin, title="Grafikdesign")
        OfferDetail.objects.create(
            offer=self.offer, title="Basic", revisions=2,
            delivery_time_in_days=5, price=100, features=["Logo"],
            offer_type="basic")
        self.client.force_login(self.admin)

    def test_changelist_is_reachable(self):
        response = self.client.get(
            reverse("admin:offers_app_offer_changelist"))

        self.assertEqual(response.status_code, 200)

    def test_add_page_is_reachable(self):
        response = self.client.get(reverse("admin:offers_app_offer_add"))

        self.assertEqual(response.status_code, 200)

    def test_change_page_shows_details_inline(self):
        response = self.client.get(reverse(
            "admin:offers_app_offer_change", args=[self.offer.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="details-0-price"')


class OfferDetailOrderApiTests(OfferSingleApiBaseTestCase):
    def test_retrieved_details_keep_creation_order(self):
        response = self.client.get(self.single_url)

        ids = [detail["id"] for detail in response.data["details"]]
        self.assertEqual(ids, [self.detail_ids["basic"],
                               self.detail_ids["standard"],
                               self.detail_ids["premium"]])
