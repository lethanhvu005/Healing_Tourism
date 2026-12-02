from django.db import migrations


def reset(apps, schema_editor):
    # Existing reviews have no recorded moderation. They are now PENDING, never silently approved.
    apps.get_model('catalog', 'Tour').objects.update(rating_avg=0, review_count=0)


class Migration(migrations.Migration):
    dependencies = [('content', '0003_contentasset_contentcategory_contententry_and_more')]
    operations = [migrations.RunPython(reset, migrations.RunPython.noop)]
