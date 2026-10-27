from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.academics.models import Discipline, Semester
from apps.assignments.models import Assignment
from apps.attendance.models import Attendance
from apps.grades.models import Grade
from apps.users.models import User
from apps.users.services import register


class Command(BaseCommand):
    help = "Create a local-only sample account. Does not modify existing accounts."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is available only in development.")
        if User.objects.filter(email="demo@ballum.local").exists():
            self.stdout.write("Demo account already exists; no changes made.")
            return
        user=register(email="demo@ballum.local",password="DemoBallum2026!",first_name="Александра")
        user.study_profile.group_name="ИВТ-201"
        user.study_profile.course=2
        user.study_profile.save()
        today=timezone.localdate()
        semester=Semester.objects.create(owner=user,name=f"Осенний семестр · {today.year}",course=2,starts_on=today-timedelta(days=55),ends_on=today+timedelta(days=80))
        subjects=[("Математический анализ","Елена Викторовна",Decimal("18.50"),Decimal("22.00")),("Программирование","Андрей Сергеевич",Decimal("23.75"),Decimal("25.00")),("Базы данных","Мария Александровна",Decimal("20.00"),Decimal("21.50")),("Английский язык","Ольга Николаевна",Decimal("24.00"),Decimal("23.50")),("Дискретная математика","Дмитрий Алексеевич",Decimal("16.25"),Decimal("19.00"))]
        for index,(name,teacher,first,second) in enumerate(subjects):
            subject=Discipline.objects.create(owner=user,semester=semester,name=name,teacher=teacher,description="Демонстрационные записи: их можно редактировать и удалять.")
            for number,score in enumerate((first,second),1):
                work=Assignment.objects.create(owner=user,discipline=subject,title=f"Практическая работа № {number}",kind="practical",max_score=25,status="done")
                Grade.objects.create(owner=user,assignment=work,score=score,received_on=today-timedelta(days=number+index))
            Assignment.objects.create(owner=user,discipline=subject,title=["Интегралы: домашняя работа","Лабораторная № 3: коллекции","Проектирование схемы БД","Подготовить презентацию","Задачи на графы"][index],kind="lab" if index==1 else "homework",max_score=20,deadline=timezone.now()+timedelta(days=[1,2,3,-1,5][index],hours=2),status="in_progress" if index<2 else "todo",description="Проверьте условие, подготовьте решение и сохраните результат.")
            for day in range(1,7):
                status="excused" if index==2 and day==3 else "absent" if index==4 and day in (2,5) else "present"
                Attendance.objects.create(owner=user,discipline=subject,occurred_at=timezone.now()-timedelta(days=day,hours=index),status=status)
        self.stdout.write(self.style.SUCCESS("Demo account created: demo@ballum.local (see README for the local-only password)."))
