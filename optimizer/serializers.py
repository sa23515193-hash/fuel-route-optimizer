from rest_framework import serializers

class OptimizeRequestSerializer(serializers.Serializer):
    start = serializers.CharField(max_length=180)
    destination = serializers.CharField(max_length=180)
    max_range_miles = serializers.FloatField(default=500, min_value=1, max_value=2000)
    mpg = serializers.FloatField(default=10, min_value=1, max_value=100)
    corridor_miles = serializers.FloatField(default=15, min_value=1, max_value=100)
