from rest_framework.viewsets import ModelViewSet
from apps.assignments import selectors, services
from apps.assignments.serializers import AssignmentSerializer


class AssignmentViewSet(ModelViewSet):
    serializer_class = AssignmentSerializer
    def get_queryset(self):
        return selectors.filtered_assignments(user=self.request.user, params=self.request.query_params)

    def perform_destroy(self, instance):
        services.delete_assignment(user=self.request.user, instance=instance)
