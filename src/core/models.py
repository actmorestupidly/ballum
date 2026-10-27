import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class OwnedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    owner_relation_fields = ()

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        for name in self.owner_relation_fields:
            related = getattr(self, name, None)
            if related is not None and related.owner_id != self.owner_id:
                raise ValidationError({name: "Запись должна принадлежать вашему аккаунту."})
