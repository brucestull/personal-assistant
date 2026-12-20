# app_tracker/api/urls.py

from rest_framework.routers import DefaultRouter

from app_tracker.api import views

router = DefaultRouter()
router.register(r"applications", views.ApplicationViewSet, basename="api-application")
router.register(r"projects", views.ProjectViewSet, basename="api-project")
router.register(r"hosts", views.HostViewSet, basename="api-host")
router.register(
    r"ssh-connections", views.SSHConnectionViewSet, basename="api-ssh-connection"
)
router.register(
    r"operating-systems", views.OperatingSystemViewSet, basename="api-operating-system"
)
router.register(r"rams", views.RamViewSet, basename="api-ram")
router.register(
    r"language-framework-systems",
    views.LanguageFrameworkSystemViewSet,
    basename="api-lfs",
)
router.register(
    r"organizational-concepts",
    views.OrganizationalConceptViewSet,
    basename="api-organizational-concept",
)
router.register(r"labels", views.LabelViewSet, basename="api-label")
router.register(r"notes", views.NoteViewSet, basename="api-note")
router.register(r"urls", views.URLViewSet, basename="api-url")
router.register(r"django-models", views.DjangoModelViewSet, basename="api-django-model")

urlpatterns = router.urls
