
from django.db import models

from django.utils import timezone
import os

class StockHolder(models.Model):
    objects = None
    security_abbr = models.CharField(max_length=100, verbose_name="证券简称")
    holder_name = models.CharField(max_length=200, verbose_name="持有人名称")
    total_holding = models.BigIntegerField(verbose_name="总持有数量")
    holding_ratio = models.FloatField(verbose_name="持有比例(%)")
    normal_account_holding = models.BigIntegerField(verbose_name="普通证券账户持有数量")
    credit_account_holding = models.BigIntegerField(verbose_name="投资者信用证券账户持有数量")
    contact_address = models.TextField(verbose_name="通讯地址")
    phone_number = models.CharField(max_length=50, verbose_name="联系电话")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "股票持有人"
        verbose_name_plural = "股票持有人"
        ordering = ['-total_holding']

    def __str__(self):
        return f"{self.holder_name} - {self.security_abbr}"


class CompanyNews(models.Model):
    title = models.CharField(max_length=200, verbose_name="新闻标题")
    content = models.TextField(verbose_name="新闻内容")
    publish_date = models.DateTimeField(default=timezone.now, verbose_name="发布时间")
    is_active = models.BooleanField(default=True, verbose_name="是否显示")

    class Meta:
        verbose_name = "企业新闻"
        verbose_name_plural = "企业新闻"
        ordering = ['-publish_date']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.publish_date:
            self.publish_date = timezone.now()
        super().save(*args, **kwargs)


class BackgroundSetting(models.Model):
    name = models.CharField(max_length=100, verbose_name="背景名称")
    image = models.ImageField(upload_to='backgrounds/', verbose_name="背景图片")
    is_active = models.BooleanField(default=False, verbose_name="是否启用")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="创建时间")

    class Meta:
        verbose_name = "背景设置"
        verbose_name_plural = "背景设置"
        ordering = ['-is_active', '-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.is_active:
            # 禁用其他背景
            BackgroundSetting.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)

    @property
    def image_url(self):
        """返回图片的URL"""
        if self.image and hasattr(self.image, 'url'):
            return self.image.url
        return None