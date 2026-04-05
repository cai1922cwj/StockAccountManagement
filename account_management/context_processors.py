from django.conf import settings
from .models import BackgroundSetting


def company_info(request):
    """添加上下文信息"""
    try:
        # 获取当前激活的背景
        active_background = BackgroundSetting.objects.filter(is_active=True).first()
        if active_background and active_background.image_url:
            background_url = active_background.image_url
        else:
            background_url = settings.DEFAULT_BACKGROUND
    except:
        background_url = settings.DEFAULT_BACKGROUND

    return {
        'company_name': settings.COMPANY_NAME,
        'company_contact': settings.COMPANY_CONTACT,
        'background_url': background_url,
    }