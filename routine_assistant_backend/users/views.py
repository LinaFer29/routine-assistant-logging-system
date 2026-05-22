from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import (
    CaregiverSerializer,
    ElderlySerializer,
    UserRegisterSerializer,
    CustomTokenObtainPairSerializer,
)
from .models import Caregiver, Elderly
import logging

auth_logger = logging.getLogger("authentication")
error_logger = logging.getLogger("errors")


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


# class RegisterUserView(APIView):
#     def post(self, request):
#         serializer = UserRegisterSerializer(data=request.data)
#         if serializer.is_valid():
#             serializer.save()
#             auth_logger.info(f'Usuario creado correctamente | user_id={serializer.instance.id}')
#             return Response({"message": "Usuario creado correctamente"}, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegisterUserView(APIView):

    def post(self, request):

        serializer = UserRegisterSerializer(data=request.data)

        try:
            if serializer.is_valid():
                user = serializer.save()
                auth_logger.info(
                    f"Nuevo cuidador registrado | user_id={user.id} | username={user.username}"
                )
                return Response(
                    {"message": "Usuario creado correctamente"},
                    status=status.HTTP_201_CREATED,
                )

            auth_logger.warning(f"Registro inválido | errores={serializer.errors}")

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:

            error_logger.error(f"Error registrando usuario | detalle={str(e)}")

            return Response(
                {"error": "Error interno"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CaregiverViewSet(viewsets.ModelViewSet):
    queryset = Caregiver.objects.all()
    serializer_class = CaregiverSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Caregiver.objects.filter(user=self.request.user)


class ElderlyViewSet(viewsets.ModelViewSet):
    queryset = Elderly.objects.all()
    serializer_class = ElderlySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Elderly.objects.filter(caregiver__user=self.request.user)
    
    def perform_destroy(self, instance):

        elderly_name = f"{instance.user.first_name} {instance.user.last_name}".strip()
        if not elderly_name:
            elderly_name = instance.user.username

        auth_logger.warning(
            f'Adulto mayor eliminado | elderly_id={instance.id} | name="{elderly_name}" | caregiver_id={self.request.user.id}'
        )

        instance.delete()


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "id": request.user.id,
                "username": request.user.username,
                "role": request.user.role,
            }
        )
