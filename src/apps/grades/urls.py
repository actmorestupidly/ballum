from rest_framework.routers import DefaultRouter
from apps.grades.views import GradeViewSet

router = DefaultRouter()
router.register("grades", GradeViewSet, basename="grade")
urlpatterns = router.urls
