from django.contrib import admin
from .models import StockHolder, CompanyNews, BackgroundSetting

@admin.register(StockHolder)
class StockHolderAdmin(admin.ModelAdmin):
    list_display = ('holder_name', 'security_abbr', 'total_holding', 'holding_ratio', 'phone_number')
    list_filter = ('security_abbr',)
    search_fields = ('holder_name', 'security_abbr')
    ordering = ('-total_holding',)

@admin.register(CompanyNews)
class CompanyNewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'publish_date', 'is_active')
    list_filter = ('is_active', 'publish_date')
    search_fields = ('title', 'content')

@admin.register(BackgroundSetting)
class BackgroundSettingAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)