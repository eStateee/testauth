from rest_framework import status, viewsets, views
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from accounts.models import User, AccessRoleRule, UserRefreshToken
from api.serializers import (
    RegisterSerializer,
    LoginSerializer,
    RefreshTokenSerializer,
    UserMeSerializer,
    SetRoleSerializer,
    AccessRoleRuleSerializer,
    MockArticleSerializer,
    MockOrderSerializer,
)
from api.utils import generate_access_token, generate_refresh_token
from django.utils import timezone
from api.permissions import CustomRBACPermission


class RegisterView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(
                {"detail": "User registered successfully."},
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            access_token = generate_access_token(user)
            refresh_token = generate_refresh_token(user)
            return Response(
                {"access_token": access_token, "refresh_token": refresh_token},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RefreshView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        if serializer.is_valid():
            token_str = serializer.validated_data["refresh_token"]
            try:
                refresh_obj = UserRefreshToken.objects.get(token=token_str)
                if refresh_obj.expires_at < timezone.now():
                    refresh_obj.delete()
                    return Response(
                        {"detail": "Refresh token expired."},
                        status=status.HTTP_401_UNAUTHORIZED,
                    )

                user = refresh_obj.user
                refresh_obj.delete()  # delete old one

                access_token = generate_access_token(user)
                new_refresh_token = generate_refresh_token(user)
                return Response(
                    {"access_token": access_token, "refresh_token": new_refresh_token},
                    status=status.HTTP_200_OK,
                )
            except UserRefreshToken.DoesNotExist:
                return Response(
                    {"detail": "Invalid refresh token."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(views.APIView):
    permission_classes = [IsAuthenticated]  # need to be authenticated to logout

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        if serializer.is_valid():
            token_str = serializer.validated_data["refresh_token"]
            try:
                refresh_obj = UserRefreshToken.objects.get(
                    token=token_str, user=request.user
                )
                refresh_obj.delete()
                return Response(
                    {"detail": "Logged out successfully."}, status=status.HTTP_200_OK
                )
            except UserRefreshToken.DoesNotExist:
                return Response(
                    {"detail": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserMeView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserMeSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserMeSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        user = request.user
        user.is_active = False
        user.save()
        UserRefreshToken.objects.filter(user=user).delete()
        return Response(
            {"detail": "User deactivated and logged out from all devices."},
            status=status.HTTP_204_NO_CONTENT,
        )


class AccessRoleRuleViewSet(viewsets.ModelViewSet):
    permission_classes = [CustomRBACPermission]
    business_element_codename = "rules"
    queryset = AccessRoleRule.objects.all()
    serializer_class = AccessRoleRuleSerializer


class SetUserRoleView(views.APIView):
    permission_classes = [CustomRBACPermission]
    business_element_codename = "rules"

    def patch(self, request, uuid):
        try:
            user = User.objects.get(id=uuid)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = SetRoleSerializer(data=request.data)
        if serializer.is_valid():
            user.role_id = serializer.validated_data["role_id"]
            user.save()
            return Response(
                {"detail": "Role updated successfully."}, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BaseMockViewSet(viewsets.ViewSet):
    permission_classes = [CustomRBACPermission]

    def list(self, request):
        self.check_permissions(request)
        data = self.mock_db
        # Apply filtering for read_permission only
        from accounts.models import AccessRoleRule

        rule = AccessRoleRule.objects.get(
            role=request.user.role, element__codename=self.business_element_codename
        )
        if not rule.read_all_permission:
            data = [item for item in data if item.get("owner_id") == request.user.id]
        return Response(data)

    def retrieve(self, request, pk=None):
        self.check_permissions(request)
        obj = next((item for item in self.mock_db if str(item["id"]) == str(pk)), None)
        if not obj:
            return Response(status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, obj)
        return Response(obj)

    def create(self, request):
        self.check_permissions(request)
        new_id = max([item["id"] for item in self.mock_db] + [0]) + 1
        data = request.data.copy()
        data["id"] = new_id
        data["owner_id"] = request.user.id
        self.mock_db.append(data)
        return Response(data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        self.check_permissions(request)
        obj = next((item for item in self.mock_db if str(item["id"]) == str(pk)), None)
        if not obj:
            return Response(status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, obj)
        obj.update(request.data)
        return Response(obj)

    def destroy(self, request, pk=None):
        self.check_permissions(request)
        obj = next((item for item in self.mock_db if str(item["id"]) == str(pk)), None)
        if not obj:
            return Response(status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, obj)
        self.mock_db.remove(obj)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MockArticlesViewSet(BaseMockViewSet):
    business_element_codename = "articles"
    mock_db = []


class MockOrdersViewSet(BaseMockViewSet):
    business_element_codename = "orders"
    mock_db = []
