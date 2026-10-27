from django.contrib import admin
from apps.academics.models import Discipline, Semester, StudyProfile

admin.site.register([Discipline, Semester, StudyProfile])
