from rest_framework import serializers
from .models import Store, BusinessHour, PollStatus

class StoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = "__all__"

class BusinessHourSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessHour
        fields = "__all__"

class PollStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = PollStatus
        fields = "__all__"
