from django.http import JsonResponse, FileResponse
from django.views.decorators.csrf import csrf_exempt
from .tasks import generate_report_async
from .models import Report
import os

@csrf_exempt
def trigger_report(request):
    if request.method == "POST":
        report_id = generate_report_async()  # <-- generate CSV using compute_report_rows
        return JsonResponse({"report_id": report_id})
    return JsonResponse({"error": "Invalid method"}, status=405)

@csrf_exempt
def get_report(request):
    if request.method == "GET":
        report_id = request.GET.get("report_id")
        if not report_id:
            return JsonResponse({"error": "report_id is required"}, status=400)

        try:
            report = Report.objects.get(report_id=report_id)
        except Report.DoesNotExist:
            return JsonResponse({"error": "Invalid report_id"}, status=404)

        if report.status == "Running":
            return JsonResponse({"status": "Running"})

        elif report.status == "Complete":
            csv_path = report.csv_file.path
            if os.path.exists(csv_path):
                return FileResponse(
                    open(csv_path, "rb"),
                    as_attachment=True,
                    filename=os.path.basename(csv_path),
                )
            return JsonResponse({"error": "CSV file not found"}, status=500)

    return JsonResponse({"error": "Invalid method"}, status=405)
