from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductSerializer, ProductSearchResultSerializer, ProductCreateSerializer
from .ranking import rank_products


class ProductSearchView(APIView):
    """
    GET /api/products/search?q=<query>&limit=20&category_filter=Smartphones
    Protected — requires JWT.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response(
                {"error": "Query parameter 'q' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            limit = int(request.query_params.get('limit', 20))
            limit = min(max(limit, 1), 100)  # clamp between 1 and 100
        except (ValueError, TypeError):
            limit = 20

        category_filter = request.query_params.get('category_filter', '').strip()

        # ── Fetch candidate products ──────────────────────────────────────
        # Pull products that could possibly match via any tier.
        # Using DB-level OR filter first so we don't load all 1000 rows.
        q_lower = query.lower()

        db_filter = (
            Q(category__icontains=q_lower) |
            Q(tags__icontains=q_lower) |
            Q(product_name__icontains=q_lower) |
            Q(product_description__icontains=q_lower)
        )

        candidates = Product.objects.filter(db_filter)
        if category_filter:
            candidates = candidates.filter(category__iexact=category_filter)

        # ── Rank in Python ────────────────────────────────────────────────
        ranked = rank_products(list(candidates), query)

        total_results = len(ranked)
        page = request.query_params.get('page', 1)
        try:
            page = int(page)
        except (ValueError, TypeError):
            page = 1

        # Manual pagination
        start = (page - 1) * limit
        end = start + limit
        page_results = ranked[start:end]

        # Attach score + reason onto model instances for the serializer
        result_objects = []
        for product, score, reason in page_results:
            product.relevance_score = score
            product.rank_reason = reason
            result_objects.append(product)

        serializer = ProductSearchResultSerializer(result_objects, many=True)

        # Log search query asynchronously via Celery
        from analytics.tasks import log_search_query
        log_search_query.delay(
            user_id=request.user.id,
            query=query,
            results_count=total_results,
            category_filter=category_filter,
        )

        return Response(
            {
                "query": query,
                "total_results": total_results,
                "page": page,
                "limit": limit,
                "total_pages": (total_results + limit - 1) // limit if total_results else 1,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ProductDetailView(APIView):
    """GET /api/products/<id> — Protected."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response(
                {"error": f"Product with id {pk} not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ProductSerializer(product)
        return Response(serializer.data)


class ProductByCategoryView(APIView):
    """GET /api/products/category/<category> — Protected."""
    permission_classes = [IsAuthenticated]

    def get(self, request, category):
        products = Product.objects.filter(category__iexact=category)
        if not products.exists():
            return Response(
                {"error": f"No products found in category '{category}'."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ProductSerializer(products, many=True)
        return Response(
            {
                "category": category,
                "count": products.count(),
                "results": serializer.data,
            }
        )


class ProductCreateView(APIView):
    """POST /api/products — Admin only."""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        product = serializer.save()
        return Response(
            ProductSerializer(product).data,
            status=status.HTTP_201_CREATED,
        )


class ProductListView(APIView):
    """GET /api/products — returns all products (paginated). Protected."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = Product.objects.all().order_by('id')
        page = int(request.query_params.get('page', 1))
        limit = min(int(request.query_params.get('limit', 20)), 100)
        start = (page - 1) * limit
        end = start + limit
        total = products.count()
        serializer = ProductSerializer(products[start:end], many=True)
        return Response(
            {
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": (total + limit - 1) // limit,
                "results": serializer.data,
            }
        )
