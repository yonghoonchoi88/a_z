from django.db import migrations

# 처음부터 있어야 하는 기준 정보
# - DB 를 새로 만들거나 팀원이 받아도 migrate 한 번이면 자동으로 생깁니다.
# - 이미 있으면 그대로 둡니다. (get_or_create)
DEVICES = [
    {"code": "web-upload", "name": "웹 업로드", "type": "upload"},
    {"code": "camera-01", "name": "컨베이어 카메라 1", "type": "camera"},
]
AI_MODELS = [
    {"model_key": "kimchi-yolo11-exp001", "name": "YOLO11 exp001 (final_best.pt)", "imgsz": 1280, "conf": 0.25},
]


def seed(apps, schema_editor):
    Device = apps.get_model("inspections", "Device")
    AIModel = apps.get_model("inspections", "AIModel")

    for d in DEVICES:
        Device.objects.get_or_create(code=d["code"], defaults=d)

    for m in AI_MODELS:
        AIModel.objects.get_or_create(model_key=m["model_key"], defaults=m)


class Migration(migrations.Migration):

    dependencies = [
        ("inspections", "0002_device_is_device_on_inferenceattempt_is_device_on"),
    ]

    operations = [
        # 되돌릴 때(migrate inspections 0002)는 아무것도 지우지 않습니다. (검사 기록이 PROTECT 로 연결돼 있을 수 있음)
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]