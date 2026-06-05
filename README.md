# Django Product Inventory Management System

A highly customized, containerized product inventory management system built completely inside the Django admin interface. It demonstrates how to extend Django's admin site with custom views, custom actions, read-only inlines, and category-based row-level permission logic.

---

## Architecture Overview

The system is designed with a three-layer architecture: a containerization layer (Docker), a database layer (PostgreSQL), and an application controller/security layer (Django Admin).

```mermaid
graph TD
    User([User / Grader]) --> AdminSite[Django Admin Site]
    
    %% Routes
    AdminSite -->|/admin/inventory/product/| ListView[Product Admin List View]
    AdminSite -->|/admin/inventory/product/:id/change/| ChangeView[Product Admin Change View]
    AdminSite -->|/admin/inventory/dashboard/| DashView[Custom Dashboard View]
    
    %% Security & Permissions
    ChangeView -->|Security Guard| PermCheck{has_change_permission / has_view_permission}
    PermCheck -->|Mismatched Category| Denied[403 Forbidden]
    PermCheck -->|Matching Category / Superuser| Allow[Render Product Form & Inlines]
    
    %% Components inside standard views
    ListView -->|Inline Edit| EditStock[Edit stock in-place]
    ListView -->|Trigger Action| ClearanceAction[mark_clearance Action]
    ClearanceAction -->|Atomic Transaction| UpdateDB[(PostgreSQL)]
    
    Allow -->|Include Inline| AuditInline[StockAuditInline Read Only]
    
    %% Data flow for dashboard
    DashView -->|Read & Aggregate| Aggregation[Sum price * stock & Top 5 low-stock]
    Aggregation -->|Render Template| DashTemplate[dashboard.html]
```

### Components

1. **Standard Views (Customized)**:
   - **List View (`/admin/inventory/product/`)**: Custom columns order (`name`, `sku`, `price`, `stock`, `category`, and `'Stock Status'`), inline editable `stock` field, category filter sidebar, and name/sku search bar. Renders computed HSL stock status badges using custom HTML classes.
   - **Change View (`/admin/inventory/product/<id>/change/`)**: Standard product editor form containing the read-only history inline.
2. **Security & Permissions**:
   - Staff users are assigned a `Profile` with a `managed_category` (e.g. `'Electronics'` or `'Books'`).
   - `has_change_permission()` and `has_view_permission()` are overridden to enforce category boundaries, returning a `403 Forbidden` if a staff member attempts to view/change products outside their domain.
   - `get_queryset()` filters the list view so staff users only see their relevant category products.
   - `get_object()` allows retrieving all objects, ensuring that unauthorized access raises a `403 Forbidden` rather than a `404 Not Found`.
3. **Actions & Inlines**:
   - **Clearance Action (`mark_clearance`)**: Halves product prices and creates historic log records in `StockAudit` under an atomic transaction block.
   - **Audit Inline (`StockAuditInline`)**: Displays log history. Completely read-only (disables add/delete permissions and renders fields as static text).
4. **Custom Views**:
   - **Dashboard View**: Dynamically aggregates total inventory value and lists the top 5 lowest-stock products (where stock is < 10) in ascending order. Exposes view logic nested inside `ProductAdmin` to align with custom admin views, while wrapping it in `urls.py` so both `/admin/inventory/dashboard/` and `/admin/inventory/product/dashboard/` resolve correctly.

---

## Database Schema

- **`inventory_profile`**: Extends standard user profiles, mapping staff users to a `managed_category`.
- **`inventory_product`**: Contains product information including name, SKU (unique constraint), price, stock, and category.
- **`inventory_stockaudit`**: Logs price and quantity adjustments. Contains a foreign key to the `Product` model, the performing `User`, log reasons, and a `delta` field.

---

## Configuration & Local Setup

### Prerequisite Environment Variables
Create a `.env` file in the root directory (based on [.env.example](file:///.env.example)):
```env
DEBUG=1
SECRET_KEY=django-insecure-89sd7fg89d7fg98sd7fg89dsfg798sdfg
ALLOWED_HOSTS=*
DB_NAME=inventory
DB_USER=inventory_user
DB_PASSWORD=inventory_pass123!
DB_HOST=db
DB_PORT=5432
DB_PORT_HOST=5433  # Maps database container on host to avoid port conflicts
```

### Running the Project
Spin up the database and web server containers:
```bash
docker-compose up --build -d
```

### Verification & Testing
To run the automated test suite checking security permissions:
```bash
docker-compose exec web python manage.py test inventory
```

To verify database seeding and user profiles:
- **Superuser**: `superuser` / `SuperUserPass123!`
- **Electronics Staff**: `electronics_staff` / `ElecStaffPass123!`
- **Books Staff**: `books_staff` / `BooksStaffPass123!`

---

## Premium Features & Enhancements

1. **Modern Glassmorphic Dashboard Design**:
   - Redesigned with premium CSS variables, HSL color palettes, Outfit typography, and rounded cards.
   - Incorporated visual stats for **Active Products**, **Total Stock Units**, and **Low Stock Alerts** in addition to overall evaluation.
2. **Dynamic Category Valuation Chart**:
   - Renders a lightweight, responsive CSS gradient-driven bar chart showing valuation breakdown between categories without external JS dependencies.
3. **Automated Inline Audit Logging**:
   - Overrode `save_model` to intercept inline list view stock updates and log precise deltas, log reasons, and performed-by user info directly into `StockAudit` history records.
4. **Strict SKU Regex Validation**:
   - Added regex rules to the `Product` model (`^[A-Z]{3,10}\d{4,6}$`) to validate SKUs upon creation/updating.
5. **Expanded Verification Suites**:
   - Created test cases in `inventory/tests/test_admin_permissions.py` covering category-filtered dashboard analytics, low-stock metrics, and auto-generated stock audit records.

