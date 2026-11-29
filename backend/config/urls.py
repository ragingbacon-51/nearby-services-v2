from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def index(request):
    return JsonResponse({"service": "nearby-services-api", "api": "/api/", "admin": "/admin/"})


urlpatterns = [path("", index), path("admin/", admin.site.urls), path("api/", include("marketplace.urls"))]
