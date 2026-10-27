from rest_framework.routers import DefaultRouter
from apps.academics.views import DisciplineViewSet, SemesterViewSet

router = DefaultRouter()
router.register("semesters", SemesterViewSet, basename="semester")
router.register("disciplines", DisciplineViewSet, basename="discipline")
urlpatterns = router.urls
