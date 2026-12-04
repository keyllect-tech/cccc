from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductSize

class CategorySerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    image_upload = serializers.ImageField(source='image', required=False, allow_null=True, write_only=True)
    image_source_url = serializers.URLField(source='image_url', required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Category
        fields = [
            'id', 'name', 'name_uz', 'slug', 'image_url',
            'image_upload', 'image_source_url', 'created_at',
        ]

    def get_image_url(self, obj):
        request = self.context.get('request')
        url = None
        if obj.image:
            url = obj.image.url
        elif obj.image_url:
            url = obj.image_url

        if url:
            if request and not url.startswith('http://') and not url.startswith('https://'):
                return request.build_absolute_uri(url)
            return url
        return None

    def validate(self, attrs):
        image = attrs.get('image', getattr(self.instance, 'image', None))
        image_url = attrs.get('image_url', getattr(self.instance, 'image_url', ''))
        if image and image_url:
            raise serializers.ValidationError({
                'image_upload': 'Use either an uploaded image or an image URL, not both.'
            })
        return attrs


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    image_upload = serializers.ImageField(source='image', required=False, allow_null=True, write_only=True)
    image_source_url = serializers.URLField(source='image_url', required=False, allow_blank=True, write_only=True)
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all(), write_only=True)

    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'image_url', 'image_upload', 'image_source_url', 'alt', 'sort_order']
        read_only_fields = ['id']

    def get_image_url(self, obj):
        request = self.context.get('request')
        url = None
        if obj.image:
            url = obj.image.url
        elif obj.image_url:
            url = obj.image_url

        if url:
            if request and not url.startswith('http://') and not url.startswith('https://'):
                return request.build_absolute_uri(url)
            return url
        return None

    def validate(self, attrs):
        image = attrs.get('image', getattr(self.instance, 'image', None))
        image_url = attrs.get('image_url', getattr(self.instance, 'image_url', ''))
        if image and image_url:
            raise serializers.ValidationError({
                'image_upload': 'Use either an uploaded image or an image URL, not both.'
            })
        if not image and not image_url:
            raise serializers.ValidationError({
                'image_upload': 'Upload an image or provide an image URL.'
            })
        return attrs

class ProductSizeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSize
        fields = ['id', 'size']

class ProductListSerializer(serializers.ModelSerializer):
    # For listing, we only need the first image
    image = serializers.SerializerMethodField()
    category_slug = serializers.CharField(source='category.slug', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'name_uz', 'slug', 'price', 
            'image', 'category_slug', 'is_new', 'rating'
        ]

    def get_image(self, obj):
        for first_image in obj.images.all():
            request = self.context.get('request')
            url = None
            if first_image.image:
                url = first_image.image.url
            elif first_image.image_url:
                url = first_image.image_url

            if url:
                if request and not url.startswith('http://') and not url.startswith('https://'):
                    return request.build_absolute_uri(url)
                return url
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    sizes = ProductSizeSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_slug = serializers.CharField(source='category.slug', read_only=True)
    price = serializers.DecimalField(max_digits=12, decimal_places=0, min_value=0)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'name_uz', 'slug', 'description', 'description_uz',
            'price', 'category', 'category_name', 'category_slug', 'is_active',
            'is_new', 'rating', 'reviews_count', 'stock_quantity', 
            'characteristics', 'characteristics_uz', 'images', 'sizes', 'created_at', 'updated_at'
        ]
