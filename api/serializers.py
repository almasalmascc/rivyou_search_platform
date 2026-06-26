from rest_framework import serializers
from api.models import Product


class ProductSerializer(serializers.ModelSerializer):
    relevance_score = serializers.FloatField(read_only=True)
    rank_reason = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'product_name', 'product_description', 'category', 'tags', 'relevance_score', 'rank_reason']