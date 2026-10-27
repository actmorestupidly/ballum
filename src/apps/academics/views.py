from rest_framework.viewsets import ModelViewSet
from apps.academics import selectors, services
from apps.academics.serializers import DisciplineSerializer, SemesterSerializer


class SemesterViewSet(ModelViewSet):
    serializer_class = SemesterSerializer
    def get_queryset(self):
        return selectors.semesters(user=self.request.user)

    def perform_destroy(self, instance):
        services.delete_semester(user=self.request.user, instance=instance)


class DisciplineViewSet(ModelViewSet):
    serializer_class = DisciplineSerializer
    def get_queryset(self):
        return selectors.disciplines(user=self.request.user, semester=selectors.semester_filter(self.request.query_params))

    def perform_destroy(self, instance):
        services.delete_discipline(user=self.request.user, instance=instance)
