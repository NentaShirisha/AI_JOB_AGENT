"""Remove utm_* tracking parameters from saved job links.

Adzuna links carried our App ID in utm_source; new listings are cleaned in
jobs.providers.strip_tracking, and this cleans links saved before that.
"""

from django.db import migrations


def strip_saved_tracking(apps, schema_editor):
    from jobs.providers import strip_tracking

    Job = apps.get_model("jobs", "Job")
    for job in Job.objects.filter(url__contains="utm_").only("id", "url").iterator():
        cleaned = strip_tracking(job.url)
        if cleaned != job.url:
            Job.objects.filter(pk=job.pk).update(url=cleaned)


class Migration(migrations.Migration):
    dependencies = [("jobs", "0002_job_provider_publisher")]

    operations = [migrations.RunPython(strip_saved_tracking, migrations.RunPython.noop)]
