# monitoring/management/commands/ingest_data.py
from django.core.management.base import BaseCommand
from django.conf import settings
import os
import pandas as pd
from monitoring.models import Store, BusinessHour, PollStatus
import uuid

class Command(BaseCommand):
    help = "Ingest timezones.csv, menu_hours.csv, store_status.csv into DB"

    def handle(self, *args, **options):
        data_dir = os.path.join(settings.BASE_DIR, "data")
        tz_path = os.path.join(data_dir, "timezones.csv")
        bh_path = os.path.join(data_dir, "menu_hours.csv")
        status_path = os.path.join(data_dir, "store_status.csv")

        # --------- Timezones ---------
        if os.path.exists(tz_path):
            tz_df = pd.read_csv(tz_path)
            self.stdout.write(f"Timezones rows found: {len(tz_df)}")
            for _, row in tz_df.iterrows():
                store_id = row["store_id"]
                try:
                    store_uuid = uuid.UUID(store_id)
                except ValueError:
                    self.stdout.write(self.style.WARNING(f"Invalid UUID: {store_id}, skipping"))
                    continue

                store, created = Store.objects.get_or_create(
                    id=store_uuid,
                    defaults={"timezone_str": row.get("timezone_str", "America/Chicago")}
                )
                self.stdout.write(f"{'Created' if created else 'Exists'} Store {store.id}")
        else:
            self.stdout.write(self.style.WARNING(f"Timezones CSV not found at {tz_path}"))

        # --------- Business Hours ---------
        if os.path.exists(bh_path):
            bh_df = pd.read_csv(bh_path)
            self.stdout.write(f"BusinessHour rows found: {len(bh_df)}")
            for _, row in bh_df.iterrows():
                store_id = row["store_id"]
                try:
                    store_uuid = uuid.UUID(store_id)
                except ValueError:
                    self.stdout.write(self.style.WARNING(f"Invalid UUID: {store_id}, skipping"))
                    continue

                store, _ = Store.objects.get_or_create(
                    id=store_uuid,
                    defaults={"timezone_str": "America/Chicago"}
                )
                start_time = pd.to_datetime(row["start_time_local"]).time()
                end_time = pd.to_datetime(row["end_time_local"]).time()
                bh, created = BusinessHour.objects.get_or_create(
                    store=store,
                    day_of_week=row["dayOfWeek"],
                    defaults={"start_time_local": start_time, "end_time_local": end_time}
                )
                self.stdout.write(f"{'Created' if created else 'Exists'} BusinessHour for Store {store.id} day {row['dayOfWeek']}")
        else:
            self.stdout.write(self.style.WARNING(f"Business hours CSV not found at {bh_path}"))

        # --------- Store Status (Polls) ---------
        if os.path.exists(status_path):
            st_df = pd.read_csv(status_path)
            self.stdout.write(f"StoreStatus rows found: {len(st_df)}")
            for _, row in st_df.iterrows():
                store_id = row["store_id"]
                try:
                    store_uuid = uuid.UUID(store_id)
                except ValueError:
                    self.stdout.write(self.style.WARNING(f"Invalid UUID: {store_id}, skipping"))
                    continue

                store, _ = Store.objects.get_or_create(
                    id=store_uuid,
                    defaults={"timezone_str": "America/Chicago"}
                )
                ps, created = PollStatus.objects.get_or_create(
                    store=store,
                    timestamp_utc=pd.to_datetime(row["timestamp_utc"], utc=True),
                    defaults={"status": row["status"]}
                )
                self.stdout.write(f"{'Created' if created else 'Exists'} PollStatus for Store {store.id} at {row['timestamp_utc']}")
        else:
            self.stdout.write(self.style.WARNING(f"Store status CSV not found at {status_path}"))

        self.stdout.write(self.style.SUCCESS("✅ Data ingestion complete!"))
