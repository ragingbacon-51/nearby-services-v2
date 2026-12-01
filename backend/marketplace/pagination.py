from rest_framework import serializers

MAX_PAGE_SIZE = 100


class PageParamsSerializer(serializers.Serializer):
    limit = serializers.IntegerField(
        min_value=1, max_value=MAX_PAGE_SIZE, required=False
    )
    offset = serializers.IntegerField(min_value=0, default=0)


def paginate(request, items, default_limit):
    """Slice a queryset or list using optional ?limit= and ?offset= parameters.

    The response body stays a plain list so existing clients keep working. The total
    and the next offset travel in headers (see CORS_EXPOSE_HEADERS). Without
    parameters the first `default_limit` items are returned, as before.
    Returns (page, headers).
    """
    params = PageParamsSerializer(data=request.query_params)
    params.is_valid(raise_exception=True)
    limit = params.validated_data.get("limit", default_limit)
    offset = params.validated_data["offset"]
    total = len(items) if isinstance(items, list) else items.count()
    headers = {"X-Total-Count": str(total)}
    if offset + limit < total:
        headers["X-Next-Offset"] = str(offset + limit)
    return items[offset : offset + limit], headers
