from django.urls import path
from .views import SearchHistoryView, PopularSearchesView, SearchStatsView

urlpatterns = [
    path('search-history', SearchHistoryView.as_view(), name='search-history'),
    path('popular-searches', PopularSearchesView.as_view(), name='popular-searches'),
    path('stats', SearchStatsView.as_view(), name='search-stats'),
]
