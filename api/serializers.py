from rest_framework import serializers
from accounts.models import User, Role, AccessRoleRule, BusinessElement
from api.utils import hash_password, check_password
from django.core.exceptions import ValidationError


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = (
            "email",
            "password",
            "password_confirm",
            "first_name",
            "last_name",
            "patronymic",
        )

    def validate(self, data):
        if data["password"] != data["password_confirm"]:
            raise serializers.ValidationError("Passwords do not match.")
        return data

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")

        # Default role "User" if exists
        try:
            role = Role.objects.get(name="User")
        except Role.DoesNotExist:
            role = None

        user = User.objects.create(
            email=validated_data["email"],
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            patronymic=validated_data.get("patronymic", ""),
            password_hash=hash_password(password),
            role=role,
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get("email")
        password = data.get("password")
        try:
            user = User.objects.get(email=email)
            if not user.is_active:
                raise serializers.ValidationError("User is inactive.")
            if not check_password(password, user.password_hash):
                raise serializers.ValidationError("Invalid credentials.")
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials.")

        return {"user": user}


class RefreshTokenSerializer(serializers.Serializer):
    refresh_token = serializers.CharField()


class UserMeSerializer(serializers.ModelSerializer):
    role = serializers.StringRelatedField()

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "patronymic", "role")
        read_only_fields = ("id", "email", "role")


class SetRoleSerializer(serializers.Serializer):
    role_id = serializers.IntegerField()

    def validate_role_id(self, value):
        if not Role.objects.filter(id=value).exists():
            raise serializers.ValidationError("Role does not exist.")
        return value


class AccessRoleRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessRoleRule
        fields = "__all__"


class MockArticleSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(max_length=200)
    content = serializers.CharField()
    owner_id = serializers.UUIDField(read_only=True)


class MockOrderSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    item = serializers.CharField(max_length=200)
    quantity = serializers.IntegerField()
    owner_id = serializers.UUIDField(read_only=True)
