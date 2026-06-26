from celery import shared_task


@shared_task
def log_search_query(user_id, query, results_count, category_filter=''):
    from .models import SearchLog
    SearchLog.objects.create(
        user_id=user_id,
        query=query,
        results_count=results_count,
        category_filter=category_filter,
    )
