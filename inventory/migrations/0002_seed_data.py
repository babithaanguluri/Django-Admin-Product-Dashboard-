from django.db import migrations
from django.contrib.auth.hashers import make_password


def seed_data(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Profile = apps.get_model('inventory', 'Profile')
    Product = apps.get_model('inventory', 'Product')

    # 1. Create superuser
    superuser = User.objects.create(
        username='superuser',
        email='superuser@example.com',
        password=make_password('SuperUserPass123!'),
        is_superuser=True,
        is_staff=True
    )

    # 2. Create staff users
    elec_staff = User.objects.create(
        username='electronics_staff',
        email='elec_staff@example.com',
        password=make_password('ElecStaffPass123!'),
        is_staff=True
    )
    books_staff = User.objects.create(
        username='books_staff',
        email='books_staff@example.com',
        password=make_password('BooksStaffPass123!'),
        is_staff=True
    )

    # 3. Create profiles linking staff to categories
    Profile.objects.create(user=elec_staff, managed_category='Electronics')
    Profile.objects.create(user=books_staff, managed_category='Books')

    # 4. Create products
    # Electronics products
    elec_stock_levels = [2, 5, 8, 12, 25, 40, 60, 80, 100, 150]
    for i, stock in enumerate(elec_stock_levels, 1):
        Product.objects.create(
            name=f'Electronics Product {i}',
            sku=f'ELEC{i:04d}',
            price=99.99 + i * 50,
            stock=stock,
            category='Electronics'
        )

    # Books products
    books_stock_levels = [3, 7, 15, 20, 30, 45, 55, 70, 90, 120]
    for i, stock in enumerate(books_stock_levels, 1):
        Product.objects.create(
            name=f'Books Product {i}',
            sku=f'BOOK{i:04d}',
            price=9.99 + i * 5,
            stock=stock,
            category='Books'
        )


def reverse_seed_data(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Product = apps.get_model('inventory', 'Product')
    User.objects.filter(username__in=['superuser', 'electronics_staff', 'books_staff']).delete()
    Product.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_data, reverse_seed_data),
    ]
