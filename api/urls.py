from django.urls import path, include
from rest_framework.routers import DefaultRouter
from api.views import (
    RegisterView,
    LoginView,
    RefreshView,
    LogoutView,
    UserMeView,
    AccessRoleRuleViewSet,
    SetUserRoleView,
    MockArticlesViewSet,
    MockOrdersViewSet,
)

router = DefaultRouter()
router.register(r"admin/rules", AccessRoleRuleViewSet, basename="rules")
router.register(r"mock/articles", MockArticlesViewSet, basename="articles")
router.register(r"mock/orders", MockOrdersViewSet, basename="orders")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", RefreshView.as_view(), name="refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("users/me/", UserMeView.as_view(), name="user-me"),
    path(
        "admin/users/<uuid:uuid>/set-role/", SetUserRoleView.as_view(), name="set-role"
    ),
    path("", include(router.urls)),
]
