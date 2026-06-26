from django.contrib import admin
from .models import SearchLog


@admin.register(SearchLog)
class SearchLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'query', 'results_count', 'category_filter', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('query', 'user__username')
    readonly_fields = ('user', 'query', 'results_count', 'category_filter', 'created_at')
