from django.test import TestCase


class LegacyCollectionsPageTests(TestCase):
    def test_collections_page_redirects_to_shop(self):
        response = self.client.get("/collections.html")

        self.assertRedirects(
            response,
            "/shop.html",
            fetch_redirect_response=False,
        )
