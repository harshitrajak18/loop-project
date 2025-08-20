from django.db import models
import uuid

class Store(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    timezone_str = models.CharField(max_length=64, default="America/Chicago")

    def __str__(self):
        return f"Store {self.id}"

    def __str__(self):
        return f"Store {self.id}"

class BusinessHour(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="business_hours")
    day_of_week = models.IntegerField()  
    start_time_local = models.TimeField()
    end_time_local = models.TimeField()

    class Meta:
        indexes = [models.Index(fields=["store", "day_of_week"])]

class PollStatus(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="polls")
    timestamp_utc = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=10, choices=[("active","active"),("inactive","inactive")])

    class Meta:
        indexes = [models.Index(fields=["store", "timestamp_utc"])]

class Report(models.Model):
    report_id = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=20, default="Running")
    created_at = models.DateTimeField(auto_now_add=True)
    csv_file = models.FileField(upload_to="reports/", null=True, blank=True)

    def __str__(self):
        return self.report_id
