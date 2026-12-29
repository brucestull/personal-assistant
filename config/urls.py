# config/urls.py

"""config URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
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

from django.contrib import admin
from django.urls import include, path
from django.views.generic.base import TemplateView

from base.views import health_check
from config.settings import THE_SITE_NAME

urlpatterns = [
    path("health-check/", health_check, name="health-check"),
    path(
        "",
        TemplateView.as_view(
            template_name="home.html",
            extra_context={"the_site_name": THE_SITE_NAME},
        ),
        name="home",
    ),
    path(
        "perma/",
        TemplateView.as_view(
            template_name="true_north/perma.html",
            # template_name="true_north/templates/true_north/perma.html",
        ),
        name="perma",
    ),
    path(
        "metronome/",
        TemplateView.as_view(
            template_name="metronome.html",
            extra_context={"the_site_name": THE_SITE_NAME},
        ),
        name="metronome",
    ),
    path("admin/doc/", include("django.contrib.admindocs.urls")),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("vitals/", include("vitals.urls")),
    path("app-tracker/", include("app_tracker.urls")),
    path("unimportant-notes/", include("unimportant_notes.urls")),
    path("uc-goals/", include("uc_goals.urls")),
    path("boosts/", include("boosts.urls")),
    path("pomodo/", include("pomodo.urls")),
    path("story-line/", include("story_line.urls")),
    path("pack-it/", include("packing_list.urls")),
    path("decide/", include("decide.urls")),
    path("warcrafting/", include("warcrafting.urls", namespace="warcrafting")),
    path("kanban/", include("kanban_cabinet.urls")),
    path("true-north/", include("true_north.urls")),
    path("thoughts/", include("thoughts.urls")),
    path("thing-thought-reminder/", include("thing_thought_reminder.urls")),
    path("item-location/", include("item_location.urls")),
    path("bus-drive/", include("bus_drive.urls")),
]
