from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics import selectors as academic_queries
from apps.academics.models import StudyProfile
from apps.academics.serializers import DisciplineSerializer, SemesterSerializer
from apps.assignments import selectors as assignment_queries
from apps.assignments.enums import AssignmentStatus, WorkKind
from apps.assignments.serializers import AssignmentSerializer
from apps.attendance import selectors as attendance_queries
from apps.attendance.enums import AttendanceStatus
from apps.attendance.serializers import AttendanceSerializer
from apps.dashboard.selectors import overview
from apps.grades import selectors as grade_queries
from apps.grades.serializers import GradeSerializer
from apps.users.serializers import UserSerializer


NAVIGATION = [
    ("overview", "/", "Главная", "grid"),
    ("disciplines", "/disciplines/", "Дисциплины", "book"),
    ("assignments", "/assignments/", "Задания", "check"),
    ("grades", "/grades/", "Баллы", "chart"),
    ("attendance", "/attendance/", "Посещаемость", "calendar"),
]
PAGE_COPY = {
    "overview": ("Обзор учёбы", "Всё важное о вашем семестре — в одном месте."),
    "disciplines": ("Дисциплины", "Предметы, преподаватели и ваш прогресс."),
    "assignments": ("Задания", "Освободите голову. Здесь всё под контролем."),
    "grades": ("Баллы и результаты", "Каждая работа — шаг к вашим ста баллам."),
    "attendance": ("Посещаемость", "История занятий и понятная статистика."),
    "profile": ("Профиль и настройки", "Ваши данные, учебные периоды и предпочтения."),
    "detail": ("Дисциплина", "Работы, результаты и посещаемость предмета."),
}


def page_context(request, page, discipline_id=None):
    semesters = list(academic_queries.semesters(user=request.user))
    semester_id = academic_queries.semester_filter(request.GET)
    selected = None
    detail = None
    if discipline_id:
        detail = academic_queries.discipline_for_user(user=request.user, pk=discipline_id)
        semester_id = detail.semester_id
    if semester_id:
        selected = academic_queries.semester_for_user(user=request.user, pk=semester_id)
        request.session["semester"] = str(selected.pk)
    elif semesters:
        selected = next((item for item in semesters if str(item.pk) == request.session.get("semester")), semesters[0])
    semester_id = selected.pk if selected else None
    subjects = list(academic_queries.disciplines(user=request.user, semester=semester_id))
    tasks = list(assignment_queries.assignments(user=request.user, semester=semester_id))
    grades = list(grade_queries.grades(user=request.user, semester=semester_id))
    visits = list(attendance_queries.records(user=request.user, semester=semester_id))
    context = {"request": request}
    bootstrap = {
        "semesters": SemesterSerializer(semesters, many=True).data,
        "disciplines": DisciplineSerializer(subjects, many=True, context=context).data,
        "assignments": AssignmentSerializer(tasks, many=True, context=context).data,
        "grades": GradeSerializer(grades, many=True, context=context).data,
        "attendance": AttendanceSerializer(visits, many=True, context=context).data,
        "user": UserSerializer(request.user).data,
        "semester": str(semester_id) if semester_id else "",
        "today": timezone.localdate().isoformat(),
        "kinds": list(WorkKind.choices), "statuses": list(AssignmentStatus.choices),
        "attendanceStatuses": list(AttendanceStatus.choices),
    }
    summary = overview(user=request.user, semester=semester_id)
    if detail:
        tasks = [item for item in tasks if item.discipline_id == detail.pk]
        grades = [item for item in grades if item.assignment.discipline_id == detail.pk]
        visits = [item for item in visits if item.discipline_id == detail.pk]
        summary["attendance_stats"] = attendance_queries.statistics(
            attendance_queries.records(user=request.user, discipline=detail.pk)
        )
    if page == "assignments":
        params = request.GET.copy()
        if semester_id:
            params["semester"] = str(semester_id)
        tasks = list(assignment_queries.filtered_assignments(user=request.user, params=params))
    return {**summary, "page": page, "title": detail.name if detail else PAGE_COPY[page][0],
        "subtitle": detail.teacher if detail else PAGE_COPY[page][1], "navigation": NAVIGATION,
        "semesters": semesters, "semester": selected, "subjects": subjects, "tasks": tasks,
        "grade_rows": grades, "visit_rows": visits, "detail": detail,
        "detail_stats": next((item for item in summary["discipline_cards"] if detail and item["subject"].pk == detail.pk), None),
        "bootstrap": bootstrap, "status_choices": AssignmentStatus.choices,
        "today": timezone.localdate(), "now": timezone.now(),
        "profile": StudyProfile.objects.get_or_create(user=request.user)[0]}


@login_required
@never_cache
@ensure_csrf_cookie
def dashboard(request, page="overview", discipline_id=None):
    try:
        context = page_context(request, page, discipline_id)
    except ValidationError:
        return HttpResponseBadRequest("Некорректные параметры фильтра.")
    if request.headers.get("X-Ballum-Fragment") == "1":
        return JsonResponse({"html": render_to_string("dashboard/includes/content.html", context, request=request)})
    return render(request, "dashboard/page.html", context)


@never_cache
@ensure_csrf_cookie
def auth_page(request, mode="login", uid=None, token=None):
    if request.user.is_authenticated and mode in {"login", "register"}:
        return redirect("dashboard:overview")
    return render(request, "dashboard/auth.html", {"mode": mode, "uid": uid or "", "token": token or ""})


class OverviewAPI(APIView):
    def get(self, request):
        semester = academic_queries.semester_filter(request.query_params)
        if semester:
            academic_queries.semester_for_user(user=request.user, pk=semester)
        data = overview(user=request.user, semester=semester)
        return Response({"discipline_count": data["discipline_count"], "active_count": data["active_count"],
            "overdue_count": data["overdue_count"], "completed_count": data["completed_count"],
            "attendance": data["attendance_stats"],
            "disciplines": [{"id": str(item["subject"].pk), "name": item["subject"].name,
                "earned": str(item["earned"]), "maximum": "100.00", "planned_max": str(item["planned_max"]),
                "assessed_percent": item["assessed_percent"], "attendance": item["attendance"]} for item in data["discipline_cards"]],
            "academic_rating": None, "rating_status": "rules_not_configured"})
