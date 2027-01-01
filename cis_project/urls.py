"""
URL configuration for cis_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from events import views as event_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/signup/', event_views.student_signup, name='student_signup'),
    path('accounts/', include('django.contrib.auth.urls')),
    path('api/auth/', include('accounts.urls')),
    path('api/events/', event_views.events_api, name='api_events'),
    path('', event_views.student_page, {'page': 'home'}, name='home'),
    path('student/<slug:page>/', event_views.student_page, name='student_page'),
    path('', include('registration.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
