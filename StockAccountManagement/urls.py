from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

import os
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('account_management.urls')),
]

# 开发环境下服务媒体文件
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)