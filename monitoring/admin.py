from django.contrib import admin
from .models import Store, BusinessHour, PollStatus, Report

@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("id", "timezone_str")

@admin.register(BusinessHour)
class BusinessHourAdmin(admin.ModelAdmin):
    list_display = ("store", "day_of_week", "start_time_local", "end_time_local")
    list_filter = ("day_of_week",)

@admin.register(PollStatus)
class PollStatusAdmin(admin.ModelAdmin):
    list_display = ("store", "timestamp_utc", "status")
    list_filter = ("status",)
    ordering = ("store", "timestamp_utc")

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("report_id", "status", "created_at", "csv_file")
