from django.core.management.base import BaseCommand
from accounts.models import Role, BusinessElement, AccessRoleRule, User
from api.utils import hash_password


class Command(BaseCommand):
    help = "Seed test data: Roles, Rules, and Users"

    def handle(self, *args, **kwargs):
        manager_role, _ = Role.objects.get_or_create(name="Manager")
        user_role, _ = Role.objects.get_or_create(name="User")
        guest_role, _ = Role.objects.get_or_create(name="Guest")

        articles_el = BusinessElement.objects.get(codename="articles")

        # User role rules
        AccessRoleRule.objects.update_or_create(
            role=user_role,
            element=articles_el,
            defaults={
                "read_permission": False,
                "read_all_permission": True,
                "create_permission": True,
                "update_permission": True,
                "update_all_permission": False,
                "delete_permission": True,
                "delete_all_permission": False,
            },
        )

        # Manager role rules
        AccessRoleRule.objects.update_or_create(
            role=manager_role,
            element=articles_el,
            defaults={
                "read_permission": False,
                "read_all_permission": True,
                "create_permission": True,
                "update_permission": False,
                "update_all_permission": True,
                "delete_permission": False,
                "delete_all_permission": True,
            },
        )

        test_users = [
            {
                "email": "manager@test.com",
                "pwd": "managerpassword",
                "role": manager_role,
                "first_name": "Test",
                "last_name": "Manager",
            },
            {
                "email": "user@test.com",
                "pwd": "userpassword",
                "role": user_role,
                "first_name": "Test",
                "last_name": "User",
            },
            {
                "email": "guest@test.com",
                "pwd": "guestpassword",
                "role": guest_role,
                "first_name": "Test",
                "last_name": "Guest",
            },
        ]

        self.stdout.write("Created test users:")
        for data in test_users:
            if not User.objects.filter(email=data["email"]).exists():
                User.objects.create(
                    email=data["email"],
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    password_hash=hash_password(data["pwd"]),
                    role=data["role"],
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"- {data['email']} / {data['pwd']} (Role: {data['role'].name})"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f"- {data['email']} already exists")
                )

        self.stdout.write(self.style.SUCCESS("Successfully seeded test data"))
