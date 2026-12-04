from django.db import migrations, models


def turn_on_non_camera_devices(apps, schema_editor):
    """
    규칙을 걸기 전에, 꺼져 있는 웹 업로드(카메라가 아닌 장치)를 켜짐으로 되돌립니다.
    (꺼진 채로 남아 있으면 아래 규칙을 걸 때 에러가 납니다)
    """
    Device = apps.get_model("inspections", "Device")
    Device.objects.exclude(type="camera").update(is_device_on=True)


class Migration(migrations.Migration):

    dependencies = [
        ("inspections", "0003_seed_devices_and_model"),
    ]

    operations = [
        # 1) 기존 데이터 정리
        migrations.RunPython(turn_on_non_camera_devices, migrations.RunPython.noop),

        # 2) 규칙 추가 : 카메라가 아니면 항상 켜짐
        migrations.AddConstraint(
            model_name="device",
            constraint=models.CheckConstraint(
                condition=models.Q(("type", "camera"), ("is_device_on", True), _connector="OR"),
                name="device_only_camera_can_turn_off",
                violation_error_message="웹 업로드는 끌 수 없습니다. 카메라만 켜고 끌 수 있습니다.",
            ),
        ),
    ]