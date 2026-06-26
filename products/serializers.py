from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ('id', 'product_name', 'product_description', 'category', 'tags')

    def get_tags(self, obj):
        return obj.get_tags_list()


class ProductSearchResultSerializer(serializers.ModelSerializer):
    """Serializer for search results — includes relevance metadata."""
    tags = serializers.SerializerMethodField()
    relevance_score = serializers.FloatField(read_only=True)
    rank_reason = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = ('id', 'product_name', 'product_description', 'category', 'tags',
                  'relevance_score', 'rank_reason')

    def get_tags(self, obj):
        return obj.get_tags_list()


class ProductCreateSerializer(serializers.ModelSerializer):
    tags = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list,
    )

    class Meta:
        model = Product
        fields = ('product_name', 'product_description', 'category', 'tags')

    def validate_category(self, value):
        allowed = ['Smartphones', 'Chargers', 'Back Covers']
        if value not in allowed:
            raise serializers.ValidationError(
                f"Category must be one of: {', '.join(allowed)}"
            )
        return value

    def create(self, validated_data):
        tags_list = validated_data.pop('tags', [])
        validated_data['tags'] = ','.join(tags_list)
        return Product.objects.create(**validated_data)
