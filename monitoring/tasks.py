import csv, io, os, uuid
from django.conf import settings
from .models import Report
from .utils import compute_report_rows

def generate_report_async():
    """
    Synchronous for demo. In production, call via Celery/RQ.
    """
    report_id = str(uuid.uuid4())
    report = Report.objects.create(report_id=report_id, status="Running")

    rows = compute_report_rows()

    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    filename = f"report_{report_id}.csv"
    path = settings.REPORTS_DIR / filename

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "store_id",
            "uptime_last_hour",
            "uptime_last_day",
            "uptime_last_week",
            "downtime_last_hour",
            "downtime_last_day",
            "downtime_last_week",
        ])
        for r in rows:
            writer.writerow(r)

    report.csv_file.name = f"reports/{filename}"
    report.status = "Complete"
    report.save(update_fields=["csv_file", "status"])


    media_reports = settings.MEDIA_ROOT / "reports"
    os.makedirs(media_reports, exist_ok=True)
  
    if (settings.REPORTS_DIR != media_reports):
        import shutil
        shutil.copy2(path, media_reports / filename)

    return report_id
