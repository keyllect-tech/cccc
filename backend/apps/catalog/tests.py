from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from .models import Category, Product, ProductImage


def uploaded_png(name='catalog-test.png'):
    image = Image.new('RGB', (2, 2), color=(200, 16, 46))
    output = BytesIO()
    image.save(output, format='PNG')
    return SimpleUploadedFile(name, output.getvalue(), content_type='image/png')


class CatalogApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(
            name='Jewelry',
            name_uz='Zargarlik',
            slug='jewelry',
        )
        self.product = Product.objects.create(
            name='Silver Ring',
            name_uz='Kumush uzuk',
            slug='silver-ring',
            description='Silver ring for testing',
            description_uz='Sinov uchun kumush uzuk',
            price=150000,
            category=self.category,
            is_active=True,
            is_new=True,
            rating=4.8,
            reviews_count=10,
            stock_quantity=5,
            characteristics='Material: silver',
            characteristics_uz='Material: kumush',
        )

    def test_public_catalog_list_and_detail(self):
        health = self.client.get('/api/catalog/health/')
        products = self.client.get('/api/catalog/products/')
        categories = self.client.get('/api/catalog/categories/')
        detail = self.client.get(f'/api/catalog/products/{self.product.pk}/')

        self.assertEqual(health.status_code, 200)
        self.assertEqual(products.status_code, 200)
        self.assertEqual(products.json()['results'][0]['id'], self.product.pk)
        self.assertEqual(categories.status_code, 200)
        self.assertEqual(categories.json()['results'][0]['slug'], self.category.slug)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['category_slug'], self.category.slug)

    def test_jwt_login_and_refresh(self):
        get_user_model().objects.create_user(
            username='jwt-admin',
            password='test-password',
            is_staff=True,
        )

        login = self.client.post(
            '/api/auth/login/',
            {'username': 'jwt-admin', 'password': 'test-password'},
            format='json',
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn('access', login.json())
        self.assertIn('refresh', login.json())

        refresh = self.client.post(
            '/api/auth/refresh/',
            {'refresh': login.json()['refresh']},
            format='json',
        )
        self.assertEqual(refresh.status_code, 200)
        self.assertIn('access', refresh.json())
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access']}")
        self.assertEqual(self.client.get('/api/catalog/admin-api/products/').status_code, 200)

    def test_catalog_writes_require_staff(self):
        payload = {'name': 'New category', 'name_uz': 'Yangi', 'slug': 'new-category'}
        self.assertEqual(
            self.client.post('/api/catalog/categories/', payload, format='json').status_code,
            401,
        )

        user = get_user_model().objects.create_user(username='customer', password='test-password')
        self.client.force_authenticate(user=user)
        self.assertEqual(self.client.get('/api/catalog/categories/').status_code, 200)
        self.assertEqual(
            self.client.post('/api/catalog/categories/', payload, format='json').status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                '/api/catalog/products/',
                {
                    'name': 'Customer item',
                    'name_uz': 'Mijoz mahsuloti',
                    'slug': 'customer-item',
                    'price': '100000',
                    'category': self.category.pk,
                },
                format='json',
            ).status_code,
            403,
        )

    def test_staff_can_filter_and_mutate_catalog(self):
        admin_user = get_user_model().objects.create_user(
            username='catalog-admin',
            password='test-password',
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)

        filtered = self.client.get('/api/catalog/products/', {'category': 'jewelry', 'search': 'silver'})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual([item['id'] for item in filtered.json()['results']], [self.product.pk])
        price_filtered = self.client.get(
            '/api/catalog/products/',
            {'category__slug': 'jewelry', 'min_price': '160000'},
        )
        self.assertEqual(price_filtered.status_code, 200)
        self.assertEqual(price_filtered.json()['results'], [])

        category_response = self.client.post(
            '/api/catalog/categories/',
            {'name': 'Chains', 'name_uz': 'Zanjirlar', 'slug': 'chains'},
            format='json',
        )
        self.assertEqual(category_response.status_code, 201)
        category_id = category_response.json()['id']

        product_response = self.client.post(
            '/api/catalog/products/',
            {
                'name': 'Gold chain',
                'name_uz': 'Oltin zanjir',
                'slug': 'gold-chain',
                'price': '200000',
                'category': category_id,
            },
            format='json',
        )
        self.assertEqual(product_response.status_code, 201)
        product_id = product_response.json()['id']

        update_response = self.client.patch(
            f'/api/catalog/products/{product_id}/',
            {'price': '210000'},
            format='json',
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()['price'], '210000')

        self.assertEqual(self.client.delete(f'/api/catalog/products/{product_id}/').status_code, 204)
        self.assertEqual(self.client.delete(f'/api/catalog/categories/{category_id}/').status_code, 204)

    def test_negative_price_is_rejected(self):
        admin_user = get_user_model().objects.create_user(
            username='price-admin',
            password='test-password',
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)

        response = self.client.post(
            '/api/catalog/products/',
            {
                'name': 'Invalid price item',
                'name_uz': 'Noto‘g‘ri narx',
                'slug': 'invalid-price-item',
                'price': '-1',
                'category': self.category.pk,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('price', response.json())

    def test_results_are_paginated_and_orderable(self):
        Product.objects.bulk_create([
            Product(
                name=f'Catalog item {index}',
                name_uz=f'Katalog mahsuloti {index}',
                slug=f'catalog-item-{index}',
                price=100000 + index,
                category=self.category,
            )
            for index in range(100)
        ])

        first_page = self.client.get('/api/catalog/products/', {'ordering': 'price'})
        second_page = self.client.get('/api/catalog/products/', {'ordering': 'price', 'page': 2})

        self.assertEqual(first_page.status_code, 200)
        self.assertIsNotNone(first_page.json()['next'])
        self.assertEqual(len(first_page.json()['results']), 100)
        self.assertEqual(second_page.status_code, 200)
        self.assertEqual(len(second_page.json()['results']), 1)

    def test_image_api_requires_staff_and_serves_uploaded_file(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            '/api/catalog/admin-api/images/',
            {'product': self.product.pk, 'image_upload': uploaded_png()},
            format='multipart',
        )
        self.assertEqual(response.status_code, 401)

        admin_user = get_user_model().objects.create_user(
            username='image-admin',
            password='test-password',
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)

        with TemporaryDirectory() as media_root:
            with self.settings(MEDIA_ROOT=media_root):
                upload = self.client.post(
                    '/api/catalog/admin-api/images/',
                    {
                        'product': self.product.pk,
                        'image_upload': uploaded_png(),
                        'alt': 'Catalog photo',
                        'sort_order': 0,
                    },
                    format='multipart',
                )
                self.assertEqual(upload.status_code, 201, upload.data)
                self.assertTrue(upload.data['image_url'].startswith('http://testserver/media/'))
                served = self.client.get(upload.data['image_url'].replace('http://testserver', ''))
                try:
                    self.assertEqual(served.status_code, 200)
                    self.assertEqual(served['Content-Type'], 'image/png')
                finally:
                    served.close()

    def test_non_image_upload_is_rejected(self):
        admin_user = get_user_model().objects.create_user(
            username='invalid-image-admin',
            password='test-password',
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)
        response = self.client.post(
            '/api/catalog/admin-api/images/',
            {
                'product': self.product.pk,
                'image_upload': SimpleUploadedFile(
                    'not-an-image.png',
                    b'not an image',
                    content_type='image/png',
                ),
            },
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)


@override_settings(STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage')
class DjangoAdminCatalogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = get_user_model().objects.create_superuser(
            username='site-admin',
            email='site-admin@example.test',
            password='test-password',
        )
        self.client.force_login(self.admin_user)

    def test_models_are_registered_and_admin_pages_are_available(self):
        self.assertIn(Category, admin.site._registry)
        self.assertIn(Product, admin.site._registry)
        self.assertEqual(self.client.get('/admin/catalog/category/add/').status_code, 200)
        self.assertEqual(self.client.get('/admin/catalog/product/add/').status_code, 200)

    def test_admin_can_create_update_delete_category_product_and_upload_image(self):
        with TemporaryDirectory() as media_root:
            with self.settings(MEDIA_ROOT=media_root):
                category_response = self.client.post(
                    '/admin/catalog/category/add/',
                    {
                        'name': 'Admin category',
                        'name_uz': 'Admin kategoriya',
                        'slug': 'admin-category',
                        'image': uploaded_png('category.png'),
                    },
                )
                self.assertEqual(category_response.status_code, 302)
                category = Category.objects.get(slug='admin-category')
                self.assertTrue(category.image.name.startswith('categories/'))
                category_image_response = self.client.get(category.image.url)
                try:
                    self.assertEqual(category_image_response.status_code, 200)
                    self.assertEqual(category_image_response['Content-Type'], 'image/png')
                finally:
                    category_image_response.close()

                category_response = self.client.post(
                    f'/admin/catalog/category/{category.pk}/change/',
                    {'name': 'Updated category', 'name_uz': 'Yangilangan kategoriya', 'slug': 'updated-category'},
                )
                self.assertEqual(category_response.status_code, 302)
                category.refresh_from_db()
                self.assertEqual(category.name, 'Updated category')

                product_response = self.client.post(
                    '/admin/catalog/product/add/',
                    {
                        'name': 'Admin product',
                        'name_uz': 'Admin mahsuloti',
                        'slug': 'admin-product',
                        'description': 'Description',
                        'description_uz': 'Tavsif',
                        'price': '125000',
                        'category': str(category.pk),
                        'characteristics': '',
                        'characteristics_uz': '',
                        'is_active': 'on',
                        'stock_quantity': '1',
                        'rating': '0',
                        'reviews_count': '0',
                        'images-TOTAL_FORMS': '1',
                        'images-INITIAL_FORMS': '0',
                        'images-MIN_NUM_FORMS': '0',
                        'images-MAX_NUM_FORMS': '1000',
                        'images-0-image': uploaded_png(),
                        'images-0-image_url': '',
                        'images-0-alt': 'Admin uploaded image',
                        'images-0-sort_order': '0',
                        'sizes-TOTAL_FORMS': '0',
                        'sizes-INITIAL_FORMS': '0',
                        'sizes-MIN_NUM_FORMS': '0',
                        'sizes-MAX_NUM_FORMS': '1000',
                    },
                )
                self.assertEqual(product_response.status_code, 302)
                product = Product.objects.get(slug='admin-product')
                product_image = ProductImage.objects.get(product=product)
                self.assertTrue(product_image.image.name.startswith('products/'))

                product_response = self.client.post(
                    f'/admin/catalog/product/{product.pk}/change/',
                    {
                        'name': 'Updated product',
                        'name_uz': 'Yangilangan mahsulot',
                        'slug': 'updated-product',
                        'description': 'Description',
                        'description_uz': 'Tavsif',
                        'price': '125000',
                        'category': str(category.pk),
                        'characteristics': '',
                        'characteristics_uz': '',
                        'is_active': 'on',
                        'stock_quantity': '1',
                        'rating': '0',
                        'reviews_count': '0',
                        'images-TOTAL_FORMS': '1',
                        'images-INITIAL_FORMS': '1',
                        'images-MIN_NUM_FORMS': '0',
                        'images-MAX_NUM_FORMS': '1000',
                        'images-0-id': str(product_image.pk),
                        'images-0-product': str(product.pk),
                        'images-0-image_url': '',
                        'images-0-alt': 'Updated image alt',
                        'images-0-sort_order': '0',
                        'sizes-TOTAL_FORMS': '0',
                        'sizes-INITIAL_FORMS': '0',
                        'sizes-MIN_NUM_FORMS': '0',
                        'sizes-MAX_NUM_FORMS': '1000',
                    },
                )
                self.assertEqual(product_response.status_code, 302)
                product.refresh_from_db()
                self.assertEqual(product.name, 'Updated product')

                image_response = self.client.get(product_image.image.url)
                try:
                    self.assertEqual(image_response.status_code, 200)
                    self.assertEqual(image_response['Content-Type'], 'image/png')
                finally:
                    image_response.close()

                delete_product = self.client.post(
                    f'/admin/catalog/product/{product.pk}/delete/',
                    {'post': 'yes'},
                )
                self.assertEqual(delete_product.status_code, 302)
                self.assertFalse(Product.objects.filter(pk=product.pk).exists())

                delete_category = self.client.post(
                    f'/admin/catalog/category/{category.pk}/delete/',
                    {'post': 'yes'},
                )
                self.assertEqual(delete_category.status_code, 302)
                self.assertFalse(Category.objects.filter(pk=category.pk).exists())
