from django.db.models import Count
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SearchLog
from .serializers import SearchLogSerializer


class SearchHistoryView(APIView):
    """GET /api/analytics/search-history — current user's search history."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = min(int(request.query_params.get('limit', 20)), 100)
        logs = SearchLog.objects.filter(user=request.user)[:limit]
        serializer = SearchLogSerializer(logs, many=True)
        return Response({
            'count': SearchLog.objects.filter(user=request.user).count(),
            'results': serializer.data,
        })


class PopularSearchesView(APIView):
    """GET /api/analytics/popular-searches — top searched queries."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = min(int(request.query_params.get('limit', 10)), 50)
        popular = (
            SearchLog.objects
            .values('query')
            .annotate(search_count=Count('id'))
            .order_by('-search_count')[:limit]
        )
        return Response({
            'results': list(popular),
        })


class SearchStatsView(APIView):
    """GET /api/analytics/stats — overall search statistics."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_searches = SearchLog.objects.count()
        unique_queries = SearchLog.objects.values('query').distinct().count()
        unique_users = SearchLog.objects.values('user').distinct().count()
        my_searches = SearchLog.objects.filter(user=request.user).count()

        return Response({
            'total_searches': total_searches,
            'unique_queries': unique_queries,
            'unique_users': unique_users,
            'my_searches': my_searches,
        })
