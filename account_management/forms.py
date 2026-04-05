from django import forms
from .models import StockHolder, CompanyNews, BackgroundSetting
import os

class StockHolderForm(forms.ModelForm):
    class Meta:
        model = StockHolder
        fields = '__all__'
        widgets = {
            'security_abbr': forms.TextInput(attrs={'class': 'form-control'}),
            'holder_name': forms.TextInput(attrs={'class': 'form-control'}),
            'total_holding': forms.NumberInput(attrs={'class': 'form-control'}),
            'holding_ratio': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'normal_account_holding': forms.NumberInput(attrs={'class': 'form-control'}),
            'credit_account_holding': forms.NumberInput(attrs={'class': 'form-control'}),
            'contact_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
        }


class CompanyNewsForm(forms.ModelForm):
    class Meta:
        model = CompanyNews
        fields = ['title', 'content', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入新闻标题'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': '请输入新闻内容',
                'rows': 6
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'title': '新闻标题',
            'content': '新闻内容',
            'is_active': '立即发布'
        }

    def clean_title(self):
        title = self.cleaned_data.get('title')
        if len(title) < 5:
            raise forms.ValidationError('新闻标题至少需要5个字符')
        return title

    def clean_content(self):
        content = self.cleaned_data.get('content')
        if len(content) < 10:
            raise forms.ValidationError('新闻内容至少需要10个字符')
        return content



class BackgroundSettingForm(forms.ModelForm):
    class Meta:
        model = BackgroundSetting
        fields = ['name', 'image']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '请输入背景名称'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/png,image/webp'
            }),
        }
        labels = {
            'name': '背景名称',
            'image': '背景图片'
        }
        help_texts = {
            'name': '为背景设置一个描述性的名称',
            'image': '选择要上传的背景图片文件'
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            # 检查文件扩展名
            valid_extensions = ['.jpg', '.jpeg', '.png', '.webp']
            extension = os.path.splitext(image.name)[1].lower()
            if extension not in valid_extensions:
                raise forms.ValidationError('不支持的文件格式。请上传JPG、PNG或WEBP格式的图片。')

            # 检查文件大小（10MB限制）
            if image.size > 10 * 1024 * 1024:
                raise forms.ValidationError('图片文件大小不能超过10MB。')

        return image

class ImportDataForm(forms.Form):
    excel_file = forms.FileField(
        label='选择Excel文件',
        help_text='支持.xlsx和.xls格式，系统将自动识别数据格式'
    )

    import_mode = forms.ChoiceField(
        choices=[
            ('auto', '自动识别模式（推荐）'),
            ('manual', '手动映射模式'),
        ],
        initial='auto',
        widget=forms.RadioSelect,
        label='导入模式'
    )

    clear_existing = forms.BooleanField(
        required=False,
        initial=False,
        label='导入前清空现有数据',
        help_text='注意：选中此项将删除所有现有持有人数据'
    )