from django.test import TestCase
from django.contrib.auth.models import User
from django.contrib.admin.sites import AdminSite
from django.test.client import RequestFactory

from inventory.models import Product, Profile
from inventory.admin import ProductAdmin


class ProductAdminPermissionTest(TestCase):
    def setUp(self):
        # Clear seeded data to ensure test isolation
        Product.objects.all().delete()
        User.objects.all().delete()

        self.factory = RequestFactory()
        self.site = AdminSite()
        self.product_admin = ProductAdmin(Product, self.site)
        
        self.superuser = User.objects.create_superuser('test_superuser', 'super@test.com', 'password')
        self.staff_user = User.objects.create_user('test_staffuser', 'staff@test.com', 'password', is_staff=True)
        Profile.objects.create(user=self.staff_user, managed_category='Electronics')

        self.product_electronics = Product.objects.create(name='Laptop', category='Electronics', price=1200, stock=10, sku='TESTELEC0001')
        self.product_books = Product.objects.create(name='Django Book', category='Books', price=50, stock=5, sku='TESTBOOK0001')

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

    def test_superuser_dashboard_view_aggregations(self):
        request = self.factory.get('/')
        request.user = self.superuser
        
        response = self.product_admin.dashboard_view(request)
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode()
        # Superuser should see total aggregation of both categories:
        # Electronics: Laptop (1200 * 10 = 12000.00)
        # Books: Django Book (50 * 5 = 250.00)
        # Total value: 12250.00
        self.assertIn("12250.00", content)
        # Active Products count
        self.assertIn("2", content)
        # Total Stock units (10 + 5 = 15)
        self.assertIn("15", content)

    def test_staff_user_dashboard_view_aggregations(self):
        request = self.factory.get('/')
        request.user = self.staff_user
        
        response = self.product_admin.dashboard_view(request)
        self.assertEqual(response.status_code, 200)
        
        content = response.content.decode()
        # Electronics staff should only see Electronics category:
        # Electronics: Laptop (1200 * 10 = 12000.00)
        # Total value: 12000.00 (Books are excluded)
        self.assertIn("12000.00", content)
        # Active Products count for Electronics is 1
        self.assertIn("1", content)
        # Total Stock units for Electronics is 10
        self.assertIn("10", content)
        # Books Product should not appear in the response content
        self.assertNotIn("Django Book", content)

    def test_stock_audit_created_on_save_model(self):
        # Get count before update
        initial_audit_count = self.product_electronics.audit_logs.count()
        
        # Change stock to 15 (initial was 10)
        self.product_electronics.stock = 15
        
        from django.forms import ModelForm
        class ProductForm(ModelForm):
            class Meta:
                model = Product
                fields = ['stock']
                
        form = ProductForm(instance=self.product_electronics, data={'stock': 15})
        self.assertTrue(form.is_valid())
        
        request = self.factory.post('/')
        request.user = self.superuser
        
        # Save model through ProductAdmin
        self.product_admin.save_model(request, self.product_electronics, form, change=True)
        
        # Verify that stock was saved and a StockAudit record was created
        audits = self.product_electronics.audit_logs.all()
        self.assertEqual(audits.count(), initial_audit_count + 1)
        latest_audit = audits.order_by('-created_at').first()
        self.assertEqual(latest_audit.delta, 5)
        self.assertEqual(latest_audit.performed_by, self.superuser)
        self.assertIn("Stock level adjusted from 10 to 15.", latest_audit.reason)
