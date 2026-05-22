from django.shortcuts import get_object_or_404, render

from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from activities.models import Activity
from users.models import Caregiver, Elderly
from .models import Assignment, Program
from .serializers import (
    ActivityWithProgramSerializer,
    AssignmentSerializer,
    ProgramSerializer,
)
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
import logging

activity_logger = logging.getLogger("activities")
programming_logger = logging.getLogger("programming")
assignment_logger = logging.getLogger("assignments")
error_logger = logging.getLogger("errors")


# Create your views here.
class ProgramViewSet(viewsets.ModelViewSet):
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Program.objects.filter(caregiver__user=self.request.user)

    def perform_create(self, serializer):
        caregiver = get_object_or_404(Caregiver, user=self.request.user)
        serializer.save(caregiver=caregiver)

    def perform_update(self, serializer):
        caregiver = Caregiver.objects.get(user=self.request.user)
        serializer.save(caregiver=caregiver)


class AssigmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer


class ActivitiesWithProgramView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        caregiver = Caregiver.objects.get(user=request.user)

        programs = Program.objects.filter(caregiver=caregiver).select_related(
            "activity"
        )

        activities = [program.activity for program in programs]

        serializer = ActivityWithProgramSerializer(activities, many=True)

        return Response(serializer.data)

    def post(self, request):

        try:
            caregiver = Caregiver.objects.get(user=request.user)
            elderly_id = request.data.get("elderly_id")
            elderly = get_object_or_404(
                Elderly,
                id=elderly_id,
                caregiver=caregiver
            )

            with transaction.atomic():
                # Activity
                activity = Activity.objects.create(
                    title=request.data.get("title"),
                    description=request.data.get("description"),
                    category_id=request.data.get("category"),
                )
                activity_logger.info(
                    f"Actividad creada | activity_id={activity.id} | caregiver_id={request.user.id}"
                )
                # Program
                program = Program.objects.create(
                    caregiver=caregiver,
                    activity=activity,
                    date=request.data.get("date"),
                    time=request.data.get("time"),
                    frequency=request.data.get("frequency"),
                    is_active=request.data.get("is_active", False),
                )
                programming_logger.info(
                    f"Actividad programada | program_id={program.id} | elderly_id={elderly.id}"
                )
                # Assignment
                assignment = Assignment.objects.create(
                    elderly=elderly,
                    activity=activity,
                    date=request.data.get("date"),
                    notification_time=request.data.get("time"),
                    status="pending",
                )
                assignment_logger.info(
                    f"Asignación creada | assignment_id={assignment.id} | elderly_id={elderly.id}"
                )

            return Response(
                {
                    "activity_id": activity.id,
                    "program_id": program.id,
                    "assignment_id": assignment.id,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:

            error_logger.error(
                f"Error creando actividad programada | detalle={str(e)}"
            )

            return Response(
                {"error": "Error interno del servidor"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def put(self, request, activity_id):
        caregiver = Caregiver.objects.get(user=request.user)

        # Obtener Activity asegurando que pertenece al usuario
        activity = get_object_or_404(
            Activity, id=activity_id, program__caregiver=caregiver
        )

        # Obtener Program asociado
        program = get_object_or_404(Program, activity=activity, caregiver=caregiver)

        with transaction.atomic():

            # 1. Actualizar Activity
            activity.title = request.data.get("title", activity.title)
            activity.description = request.data.get("description", activity.description)
            activity.category_id = request.data.get("category", activity.category_id)
            activity.save()
            activity_logger.info(f"Actividad actualizada | activity_id={activity.id}")

            # 2. Actualizar Program
            program.date = request.data.get("date", program.date)
            program.time = request.data.get("time", program.time)
            program.frequency = request.data.get("frequency", program.frequency)
            program.is_active = request.data.get("is_active", program.is_active)
            program.save()
            programming_logger.info(f"Horario actualizado | program_id={program.id}")
        return Response({"message": "Actividad actualizada correctamente"}, status=200)
