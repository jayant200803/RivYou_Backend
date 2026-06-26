"""
Unit tests for the product search ranking logic.
Run with: python manage.py test products
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from .models import Product
from .ranking import compute_relevance, rank_products

User = get_user_model()


def make_product(**kwargs):
    defaults = {
        'product_name': 'Test Product',
        'product_description': 'A test product description',
        'category': 'Smartphones',
        'tags': 'mobile,5g',
    }
    defaults.update(kwargs)
    return Product(**defaults)


# ── Ranking unit tests ────────────────────────────────────────────────────────

class TierOneRankingTest(TestCase):
    """Category match → Tier 1 score (0.70–1.00)"""

    def test_exact_category_match_gives_tier1_score(self):
        p = make_product(category='Smartphones', tags='mobile,5g')
        score, reason = compute_relevance(p, 'smartphone')
        self.assertGreaterEqual(score, 0.70)
        self.assertIn('Category match', reason)

    def test_category_match_with_more_tags_scores_higher(self):
        p_few = make_product(category='Smartphones', tags='mobile')
        p_many = make_product(category='Smartphones', tags='mobile,5g,smartphone,camera')
        score_few, _ = compute_relevance(p_few, 'smartphone')
        score_many, _ = compute_relevance(p_many, 'smartphone')
        self.assertGreater(score_many, score_few)

    def test_partial_query_matches_category(self):
        """'phone' should match category 'Smartphones'"""
        p = make_product(category='Smartphones', tags='')
        score, reason = compute_relevance(p, 'phone')
        self.assertGreaterEqual(score, 0.70)

    def test_case_insensitive_category_match(self):
        p = make_product(category='Smartphones', tags='')
        score_upper, _ = compute_relevance(p, 'SMARTPHONE')
        score_lower, _ = compute_relevance(p, 'smartphone')
        self.assertGreaterEqual(score_upper, 0.70)
        self.assertEqual(score_upper, score_lower)


class TierTwoRankingTest(TestCase):
    """Tag match without category match → Tier 2 score (0.40–0.69)"""

    def test_charger_with_smartphone_tag_gets_tier2(self):
        p = make_product(category='Chargers', tags='fast-charging,portable,smartphone')
        score, reason = compute_relevance(p, 'smartphone')
        self.assertGreaterEqual(score, 0.40)
        self.assertLess(score, 0.70)
        self.assertIn('Tag match', reason)

    def test_exact_tag_match_scores_higher_than_partial(self):
        p_exact = make_product(category='Chargers', tags='smartphone,portable')
        p_partial = make_product(category='Chargers', tags='smartphones-accessories,portable')
        score_exact, _ = compute_relevance(p_exact, 'smartphone')
        score_partial, _ = compute_relevance(p_partial, 'smartphone')
        self.assertGreater(score_exact, score_partial)

    def test_back_cover_with_smartphone_tag_gets_tier2(self):
        p = make_product(category='Back Covers', tags='smartphone,transparent,slim')
        score, reason = compute_relevance(p, 'smartphone')
        self.assertGreaterEqual(score, 0.40)
        self.assertLess(score, 0.70)


class TierThreeRankingTest(TestCase):
    """Name/description match → Tier 3 score (0.10–0.39)"""

    def test_name_match_gets_tier3(self):
        p = make_product(
            category='Chargers',
            tags='fast-charging',
            product_name='SuperCharge Pro Model',
            product_description='Charges any device fast',
        )
        score, reason = compute_relevance(p, 'pro')
        self.assertGreaterEqual(score, 0.10)
        self.assertLess(score, 0.40)
        self.assertIn('Name/description', reason)

    def test_description_only_match_gets_tier3(self):
        p = make_product(
            category='Chargers',
            tags='fast-charging',
            product_name='USB-C Charger',
            product_description='Compatible with all smartphone devices',
        )
        score, reason = compute_relevance(p, 'compatible')
        self.assertGreaterEqual(score, 0.10)
        self.assertLess(score, 0.40)


class TierOrderingTest(TestCase):
    """Tier 1 > Tier 2 > Tier 3 always."""

    def test_tier1_beats_tier2_beats_tier3(self):
        smartphone = make_product(category='Smartphones', tags='mobile,5g')
        charger = make_product(category='Chargers', tags='fast-charging,smartphone')
        name_only = make_product(
            category='Back Covers',
            tags='slim,transparent',
            product_name='Smartphone-style Cover',
            product_description='',
        )

        score1, _ = compute_relevance(smartphone, 'smartphone')
        score2, _ = compute_relevance(charger, 'smartphone')
        score3, _ = compute_relevance(name_only, 'smartphone')

        self.assertGreater(score1, score2, "Tier 1 should beat Tier 2")
        self.assertGreater(score2, score3, "Tier 2 should beat Tier 3")

    def test_no_match_returns_zero(self):
        p = make_product(category='Chargers', tags='fast-charging', product_name='USB-C')
        score, _ = compute_relevance(p, 'zzznomatch')
        self.assertEqual(score, 0.0)


class RankProductsTest(TestCase):
    """rank_products() returns sorted list with zeros excluded."""

    def setUp(self):
        self.products = [
            make_product(category='Chargers', tags='fast-charging,portable'),
            make_product(category='Smartphones', tags='5g,camera'),
            make_product(category='Back Covers', tags='smartphone,slim'),
            make_product(category='Chargers', tags='wireless,nomatch-tag'),
        ]

    def test_returns_sorted_descending(self):
        ranked = rank_products(self.products, 'smartphone')
        scores = [score for _, score, _ in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_excludes_zero_score_products(self):
        ranked = rank_products(self.products, 'smartphone')
        for _, score, _ in ranked:
            self.assertGreater(score, 0.0)

    def test_smartphones_appear_before_chargers(self):
        ranked = rank_products(self.products, 'smartphone')
        categories = [p.category for p, _, _ in ranked]
        smartphone_idx = next(i for i, c in enumerate(categories) if c == 'Smartphones')
        charger_idx = next((i for i, c in enumerate(categories) if c == 'Chargers'), None)
        if charger_idx is not None:
            self.assertLess(smartphone_idx, charger_idx)


# ── API integration tests ─────────────────────────────────────────────────────

class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register(self):
        res = self.client.post('/api/auth/register', {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'securepass123',
        }, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertIn('token', res.data)

    def test_login(self):
        User.objects.create_user(username='loginuser', email='login@example.com', password='pass1234')
        res = self.client.post('/api/auth/login', {
            'username': 'loginuser',
            'password': 'pass1234',
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('token', res.data)

    def test_login_invalid_credentials(self):
        res = self.client.post('/api/auth/login', {
            'username': 'nobody',
            'password': 'wrongpass',
        }, format='json')
        self.assertEqual(res.status_code, 401)

    def test_protected_endpoint_requires_token(self):
        res = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(res.status_code, 401)


class SearchAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='searcher', email='s@test.com', password='pass1234'
        )
        # Get token
        res = self.client.post('/api/auth/login', {
            'username': 'searcher', 'password': 'pass1234'
        }, format='json')
        self.token = res.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

        # Create test products
        Product.objects.create(
            id=1, product_name='iPhone 15 Pro', category='Smartphones',
            tags='5g,camera,performance', product_description='Flagship phone'
        )
        Product.objects.create(
            id=2, product_name='USB-C Fast Charger', category='Chargers',
            tags='fast-charging,portable,smartphone', product_description='Charges phones'
        )
        Product.objects.create(
            id=3, product_name='Galaxy Back Cover', category='Back Covers',
            tags='slim,transparent', product_description='Protects your smartphone'
        )

    def test_search_returns_smartphones_first(self):
        res = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(res.status_code, 200)
        results = res.data['results']
        self.assertGreater(len(results), 0)
        # First result must be the actual smartphone (Tier 1)
        self.assertEqual(results[0]['category'], 'Smartphones')

    def test_search_missing_query_returns_400(self):
        res = self.client.get('/api/products/search')
        self.assertEqual(res.status_code, 400)

    def test_search_empty_results_returns_gracefully(self):
        res = self.client.get('/api/products/search?q=zzznomatch')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['total_results'], 0)
        self.assertEqual(res.data['results'], [])

    def test_relevance_scores_present(self):
        res = self.client.get('/api/products/search?q=smartphone')
        for item in res.data['results']:
            self.assertIn('relevance_score', item)
            self.assertIn('rank_reason', item)

    def test_limit_parameter_respected(self):
        res = self.client.get('/api/products/search?q=smartphone&limit=1')
        self.assertLessEqual(len(res.data['results']), 1)

    def test_category_filter(self):
        res = self.client.get('/api/products/search?q=smartphone&category_filter=Chargers')
        for item in res.data['results']:
            self.assertEqual(item['category'], 'Chargers')
