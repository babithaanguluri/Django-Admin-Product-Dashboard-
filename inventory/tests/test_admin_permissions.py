from django.test import TestCase
from django.contrib.auth.models import User
from django.contrib.admin.sites import AdminSite
from django.test.client import RequestFactory

from inventory.models import Product, Profile
from inventory.admin import ProductAdmin


class ProductAdminPermissionTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.site = AdminSite()
        self.product_admin = ProductAdmin(Product, self.site)
        
        self.superuser = User.objects.create_superuser('test_superuser', 'super@test.com', 'password')
        self.staff_user = User.objects.create_user('test_staffuser', 'staff@test.com', 'password', is_staff=True)
        Profile.objects.create(user=self.staff_user, managed_category='Electronics')

        self.product_electronics = Product.objects.create(name='Laptop', category='Electronics', price=1200, stock=10, sku='TEST_ELEC_001')
        self.product_books = Product.objects.create(name='Django Book', category='Books', price=50, stock=5, sku='TEST_BOOK_001')

    def test_staff_user_can_change_product_in_category(self):
        request = self.factory.get('/')
        request.user = self.staff_user
        
        has_perm = self.product_admin.has_change_permission(request, self.product_electronics)
        self.assertTrue(has_perm)

    def test_staff_user_cannot_change_product_out_of_category(self):
        request = self.factory.get('/')
        request.user = self.staff_user
        
        has_perm = self.product_admin.has_change_permission(request, self.product_books)
        self.assertFalse(has_perm)
