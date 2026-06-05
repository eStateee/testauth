from django.core.management.base import BaseCommand
from accounts.models import Role, BusinessElement, AccessRoleRule, User
from api.utils import hash_password


class Command(BaseCommand):
    help = "Setup core system elements, Admin role and user"

    def handle(self, *args, **kwargs):
        elements = ["users", "roles", "rules", "articles", "orders"]
        for el in elements:
            BusinessElement.objects.get_or_create(name=el.capitalize(), codename=el)

        admin_role, _ = Role.objects.get_or_create(
            name="Admin", defaults={"description": "Administrator with all permissions"}
        )

        all_elements = BusinessElement.objects.all()
        for el in all_elements:
            AccessRoleRule.objects.update_or_create(
                role=admin_role,
                element=el,
                defaults={
                    "read_permission": True,
                    "read_all_permission": True,
                    "create_permission": True,
                    "update_permission": True,
                    "update_all_permission": True,
                    "delete_permission": True,
                    "delete_all_permission": True,
                },
            )

        admin_email = "admin@test.com"
        if not User.objects.filter(email=admin_email).exists():
            User.objects.create(
                email=admin_email,
                first_name="Admin",
                last_name="Admin",
                password_hash=hash_password("admin123"),
                role=admin_role,
                is_staff=True,
                is_superuser=True,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Successfully created admin user: {admin_email} / admin123"
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"Admin user {admin_email} already exists")
            )

        self.stdout.write(self.style.SUCCESS("Successfully setup core system"))
