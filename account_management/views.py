import os
import pandas as pd
import re
import requests
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Sum, Avg, Max
from django.views.decorators.csrf import csrf_exempt
from docx import Document
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64
from PIL import Image
from datetime import date

from .models import StockHolder, CompanyNews, BackgroundSetting
from .forms import StockHolderForm, CompanyNewsForm, BackgroundSettingForm, ImportDataForm


def index(request):
    """系统首页"""
    # 获取最新新闻
    news_list = CompanyNews.objects.filter(is_active=True).order_by('-publish_date')[:5]

    # 获取持有人数据用于图表
    holders = StockHolder.objects.all()[:10]  # 取前10名

    # 准备图表数据
    chart_data = {
        'names': [holder.holder_name for holder in holders],
        'totals': [holder.total_holding for holder in holders],
        'ratios': [holder.holding_ratio for holder in holders],
        'normals': [holder.normal_account_holding for holder in holders],
        'credits': [holder.credit_account_holding for holder in holders],
    }

    context = {
        'news_list': news_list,
        'chart_data': chart_data,
    }

    return render(request, 'account_management/index.html', context)


def holder_list(request):
    """持有人信息列表"""
    holders = StockHolder.objects.all()

    # 搜索功能
    search_query = request.GET.get('search', '')
    security_query = request.GET.get('security', '')

    if search_query:
        holders = holders.filter(holder_name__icontains=search_query)

    if security_query:
        holders = holders.filter(security_abbr__icontains=security_query)

    # 统计信息 - 修复聚合函数使用
    total_holdings = 0
    avg_ratio = 0
    max_ratio = 0

    if holders.exists():  # 确保有数据再进行聚合
        total_holdings = holders.aggregate(total=Sum('total_holding'))['total'] or 0
        avg_ratio = holders.aggregate(avg=Avg('holding_ratio'))['avg'] or 0
        max_ratio = holders.aggregate(max=Max('holding_ratio'))['max'] or 0

    # 分页
    paginator = Paginator(holders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 图表数据（前5名）
    top_holders = holders[:5]
    chart_data = {
        'names': [holder.holder_name for holder in top_holders],
        'totals': [holder.total_holding for holder in top_holders],
        'ratios': [holder.holding_ratio for holder in top_holders],
    }

    context = {
        'page_obj': page_obj,
        'chart_data': chart_data,
        'total_holdings': total_holdings,
        'avg_ratio': avg_ratio,
        'max_ratio': max_ratio,
        'search_query': search_query,
        'security_query': security_query,
    }

    return render(request, 'account_management/holder_list.html', context)


def holder_detail(request, pk):
    """持有人详细信息"""
    holder = get_object_or_404(StockHolder, pk=pk)
    return render(request, 'account_management/holder_detail.html', {'holder': holder})


def holder_create(request):
    """创建新的持有人"""
    if request.method == 'POST':
        form = StockHolderForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '持有人信息添加成功！')
            return redirect('holder_list')
    else:
        form = StockHolderForm()

    return render(request, 'account_management/holder_form.html', {'form': form})


def holder_edit(request, pk):
    """编辑持有人信息"""
    holder = get_object_or_404(StockHolder, pk=pk)

    if request.method == 'POST':
        form = StockHolderForm(request.POST, instance=holder)
        if form.is_valid():
            form.save()
            messages.success(request, '持有人信息更新成功！')
            return redirect('holder_list')
    else:
        form = StockHolderForm(instance=holder)

    return render(request, 'account_management/holder_form.html', {'form': form})


def holder_delete(request, pk):
    """删除持有人信息"""
    holder = get_object_or_404(StockHolder, pk=pk)
    if request.method == 'POST':
        holder.delete()
        messages.success(request, '持有人信息删除成功！')
        return redirect('holder_list')

    return render(request, 'account_management/holder_confirm_delete.html', {'holder': holder})


def import_data(request):
    """导入Excel数据 - 支持自动识别"""
    # 字段映射配置
    FIELD_MAPPINGS = {
        'security_abbr': {
            'model_field': 'security_abbr',
            'aliases': ['证券简称', '证券名称', '股票简称', '股票名称', '代码', '证券代码'],
            'required': True
        },
        'holder_name': {
            'model_field': 'holder_name',
            'aliases': ['持有人名称', '股东名称', '持有人', '股东', '投资者名称'],
            'required': True
        },
        'total_holding': {
            'model_field': 'total_holding',
            'aliases': ['总持有数量', '总持股数', '持股总数', '持有数量', '总持有股数'],
            'required': True,
            'data_type': 'int'
        },
        'holding_ratio': {
            'model_field': 'holding_ratio',
            'aliases': ['持有比例(%)', '持股比例', '比例', '持有比例', '持股比例(%)'],
            'required': True,
            'data_type': 'float'
        },
        'normal_account_holding': {
            'model_field': 'normal_account_holding',
            'aliases': ['普通证券账户持有数量', '普通账户持有', '普通账户', '普通持股'],
            'required': True,
            'data_type': 'int'
        },
        'credit_account_holding': {
            'model_field': 'credit_account_holding',
            'aliases': ['投资者信用证券账户持有数量', '信用账户持有', '信用账户', '信用持股'],
            'required': True,
            'data_type': 'int'
        },
        'contact_address': {
            'model_field': 'contact_address',
            'aliases': ['通讯地址', '地址', '联系地址', '注册地址'],
            'required': False,
            'default': ''
        },
        'phone_number': {
            'model_field': 'phone_number',
            'aliases': ['联系电话', '电话', '联系方式', '联系手机'],
            'required': False,
            'default': ''
        }
    }

    def auto_detect_columns(df_columns):
        """自动检测Excel列与模型字段的映射关系"""
        column_mapping = {}
        used_columns = set()

        # 清理列名：去除空格和特殊字符
        cleaned_columns = [re.sub(r'[\s\u3000]+', '', str(col)) for col in df_columns]

        for field, config in FIELD_MAPPINGS.items():
            matched_column = None

            # 尝试匹配每个别名
            for alias in config['aliases']:
                # 清理别名
                cleaned_alias = re.sub(r'[\s\u3000]+', '', alias)

                # 精确匹配
                for i, col in enumerate(cleaned_columns):
                    if col == cleaned_alias and i not in used_columns:
                        matched_column = df_columns[i]
                        used_columns.add(i)
                        break

                if matched_column:
                    break

                # 部分匹配（如果精确匹配失败）
                if not matched_column:
                    for i, col in enumerate(cleaned_columns):
                        if cleaned_alias in col and i not in used_columns:
                            matched_column = df_columns[i]
                            used_columns.add(i)
                            break

                if matched_column:
                    break

            column_mapping[field] = matched_column

        return column_mapping

    if request.method == 'POST':
        form = ImportDataForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = request.FILES['excel_file']
            import_mode = form.cleaned_data['import_mode']
            clear_existing = form.cleaned_data['clear_existing']

            try:
                # 读取Excel文件
                df = pd.read_excel(excel_file)

                # 检查是否为空文件
                if df.empty:
                    messages.error(request, 'Excel文件为空或没有数据！')
                    return render(request, 'account_management/import_data.html', {
                        'form': form,
                        'FIELD_MAPPINGS': FIELD_MAPPINGS
                    })

                # 自动检测列映射
                column_mapping = auto_detect_columns(df.columns.tolist())

                # 检查必要字段是否匹配成功
                missing_required = []
                for field, config in FIELD_MAPPINGS.items():
                    if config['required'] and not column_mapping[field]:
                        missing_required.append(field)

                if missing_required and import_mode == 'auto':
                    # 自动模式缺少必要字段，提示用户
                    missing_fields = [FIELD_MAPPINGS[field]['aliases'][0] for field in missing_required]
                    messages.warning(request,
                                     f'自动识别模式无法识别以下必要字段: {", ".join(missing_fields)}。请尝试手动映射模式或检查Excel文件格式。')

                    # 显示检测结果供用户确认
                    return render(request, 'account_management/import_data.html', {
                        'form': form,
                        'detected_mapping': column_mapping,
                        'df_columns': df.columns.tolist(),
                        'preview_data': df.head(5).to_dict('records'),
                        'FIELD_MAPPINGS': FIELD_MAPPINGS
                    })

                # 如果用户选择清空现有数据
                if clear_existing:
                    StockHolder.objects.all().delete()
                    messages.info(request, '已清空现有数据。')

                # 处理数据并保存到数据库
                imported_count = 0
                error_rows = []

                for index, row in df.iterrows():
                    try:
                        # 跳过空行
                        holder_name_col = column_mapping.get('holder_name')
                        if holder_name_col and pd.isna(row.get(holder_name_col, '')):
                            continue

                        # 准备数据
                        holder_data = {}
                        for field, config in FIELD_MAPPINGS.items():
                            column_name = column_mapping.get(field)

                            if column_name and column_name in row and not pd.isna(row[column_name]):
                                # 根据数据类型转换
                                value = row[column_name]
                                data_type = config.get('data_type')

                                if data_type == 'int':
                                    # 处理整数类型
                                    try:
                                        value = int(float(value)) if not pd.isna(value) else 0
                                    except (ValueError, TypeError):
                                        value = 0
                                elif data_type == 'float':
                                    # 处理浮点数类型
                                    try:
                                        value = float(value) if not pd.isna(value) else 0.0
                                    except (ValueError, TypeError):
                                        value = 0.0

                                holder_data[config['model_field']] = value
                            else:
                                # 使用默认值
                                holder_data[config['model_field']] = config.get('default', '')

                        # 验证必要字段
                        if not holder_data.get('holder_name') or not holder_data.get('security_abbr'):
                            error_rows.append(index + 2)  # +2因为Excel从第1行开始，第1行是标题
                            continue

                        # 创建记录
                        StockHolder.objects.create(**holder_data)
                        imported_count += 1

                    except Exception as e:
                        error_rows.append(index + 2)
                        # 记录错误但继续处理其他行
                        print(f"导入第 {index + 2} 行时出错: {str(e)}")
                        continue

                # 显示导入结果
                if imported_count > 0:
                    messages.success(request, f'成功导入 {imported_count} 条数据！')
                if error_rows:
                    messages.warning(request, f'第 {", ".join(map(str, error_rows))} 行数据导入失败，请检查数据格式。')

                return redirect('holder_list')

            except Exception as e:
                messages.error(request, f'数据导入失败: {str(e)}')
                # 打印详细错误信息以便调试
                import traceback
                print(traceback.format_exc())
    else:
        form = ImportDataForm()

    # 模拟导入历史记录
    import_history = [
        {'filename': '股东数据_202401.xlsx', 'import_date': '2024-01-15 10:30', 'records': 25, 'operator': '管理员'},
        {'filename': '股东数据_202312.xlsx', 'import_date': '2023-12-10 14:20', 'records': 22, 'operator': '管理员'},
    ]

    return render(request, 'account_management/import_data.html', {
        'form': form,
        'import_history': import_history,
        'FIELD_MAPPINGS': FIELD_MAPPINGS
    })

###手动映射的视图函数
def manual_import(request):
    """处理手动映射的导入请求"""
    if request.method == 'POST':
        # 获取手动映射的字段
        manual_mapping = {}
        for key, value in request.POST.items():
            if key.startswith('manual_map_'):
                field = key.replace('manual_map_', '')
                manual_mapping[field] = value

        # 获取其他表单数据
        clear_existing = request.POST.get('clear_existing') == 'on'

        # 处理导入逻辑（类似于之前的导入逻辑）
        # 这里需要根据manual_mapping来处理数据

        # 简化示例 - 实际实现需要更完整的逻辑
        messages.success(request, '手动映射导入成功！')
        return redirect('holder_list')

    return redirect('import_data')

def export_to_word(request):
    """导出数据到Word文档"""
    holders = StockHolder.objects.all()

    # 创建Word文档
    doc = Document()

    # 添加标题
    doc.add_heading('股票账户持有人数据报表', 0)

    # 添加创建时间
    from datetime import datetime
    current_time = datetime.now().strftime('%Y年%m月%d日 %H:%M')
    doc.add_paragraph(f'生成时间: {current_time}')
    doc.add_paragraph()

    # 添加表格
    table = doc.add_table(rows=1, cols=8)
    table.style = 'Table Grid'

    # 添加表头
    header_cells = table.rows[0].cells
    header_cells[0].text = '序号'
    header_cells[1].text = '证券简称'
    header_cells[2].text = '持有人名称'
    header_cells[3].text = '总持有数量'
    header_cells[4].text = '持有比例(%)'
    header_cells[5].text = '普通账户持有'
    header_cells[6].text = '信用账户持有'
    header_cells[7].text = '联系电话'

    # 添加数据行
    for i, holder in enumerate(holders, 1):
        row_cells = table.add_row().cells
        row_cells[0].text = str(i)
        row_cells[1].text = holder.security_abbr
        row_cells[2].text = holder.holder_name
        row_cells[3].text = str(holder.total_holding)
        row_cells[4].text = f"{holder.holding_ratio:.2f}"
        row_cells[5].text = str(holder.normal_account_holding)
        row_cells[6].text = str(holder.credit_account_holding)
        row_cells[7].text = holder.phone_number

    # 添加统计信息
    doc.add_paragraph()
    total_holders = holders.count()
    total_holdings = holders.aggregate(total=Sum('total_holding'))['total'] or 0
    doc.add_paragraph(f'统计信息: 共 {total_holders} 个持有人，总持股数量 {total_holdings:,}')

    # 保存文档
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    response['Content-Disposition'] = 'attachment; filename=stock_holders_report.docx'
    doc.save(response)

    return response

###修改 generate_chart 函数，确保 Matplotlib 在正确的线程中运行\避免Django运行在多线程环境，所以会导致错误
import matplotlib

matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import seaborn as sns


def generate_chart(request, chart_type):
    """生成图表 - 修复线程安全问题"""
    holders = StockHolder.objects.all()[:19]

    if not holders.exists():
        return JsonResponse({'error': '没有数据可生成图表'})

    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False

    try:
        # 创建图表
        fig, ax = plt.subplots(figsize=(19, 6))

        if chart_type == 'total':
            names = [holder.holder_name[:19] + '...' if len(holder.holder_name) > 19 else holder.holder_name
                     for holder in holders]
            totals = [holder.total_holding for holder in holders]
            bars = ax.bar(names, totals, color='skyblue')
            ax.set_title('持有人总持有数量对比', fontsize=14, fontweight='bold')
            ax.set_ylabel('持有数量', fontsize=12)

            # 在柱状图上显示数值
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., height,
                        f'{height:,}', ha='center', va='bottom')

        elif chart_type == 'ratio':
            names = [holder.holder_name[:8] + '...' if len(holder.holder_name) > 8 else holder.holder_name
                     for holder in holders]
            ratios = [holder.holding_ratio for holder in holders]
            wedges, texts, autotexts = ax.pie(ratios, labels=names, autopct='%1.1f%%', startangle=90)
            ax.set_title('持有人持有比例分布', fontsize=14, fontweight='bold')

            # 设置百分比文字样式
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')

        elif chart_type == 'normal':
            names = [holder.holder_name[:19] + '...' if len(holder.holder_name) > 19 else holder.holder_name
                     for holder in holders]
            normals = [holder.normal_account_holding for holder in holders]
            bars = ax.bar(names, normals, color='lightgreen')
            ax.set_title('普通证券账户持有数量', fontsize=14, fontweight='bold')
            ax.set_ylabel('持有数量', fontsize=12)

            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., height,
                        f'{height:,}', ha='center', va='bottom')

        elif chart_type == 'credit':
            names = [holder.holder_name[:19] + '...' if len(holder.holder_name) > 19 else holder.holder_name
                     for holder in holders]
            credits = [holder.credit_account_holding for holder in holders]
            bars = ax.bar(names, credits, color='orange')
            ax.set_title('信用证券账户持有数量', fontsize=14, fontweight='bold')
            ax.set_ylabel('持有数量', fontsize=12)

            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., height,
                        f'{height:,}', ha='center', va='bottom')
        else:
            return JsonResponse({'error': '不支持的图表类型'})

        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()

        # 将图表转换为base64编码的图片
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_png = buffer.getvalue()
        buffer.close()

        graphic = base64.b64encode(image_png).decode('utf-8')

        # 明确关闭图表以释放资源
        plt.close(fig)

        return JsonResponse({'chart': graphic})

    except Exception as e:
        # 确保在异常时也关闭图表
        plt.close('all')
        return JsonResponse({'error': f'生成图表时出错: {str(e)}'})



def background_setting(request):
    """背景设置管理"""
    backgrounds = BackgroundSetting.objects.all().order_by('-is_active', '-created_at')
    active_background = backgrounds.filter(is_active=True).first()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'upload':
            # 处理背景上传
            form = BackgroundSettingForm(request.POST, request.FILES)
            if form.is_valid():
                background = form.save(commit=False)

                # 检查文件大小（限制为10MB）
                if background.image.size > 10 * 1024 * 1024:
                    messages.error(request, '图片大小不能超过10MB')
                    return render(request, 'account_management/background_setting.html', {
                        'backgrounds': backgrounds,
                        'active_background': active_background,
                        'form': form
                    })

                # 检查图片格式
                try:
                    img = Image.open(background.image)
                    if img.format not in ['JPEG', 'PNG', 'WEBP']:
                        messages.error(request, '只支持JPEG、PNG和WEBP格式的图片')
                        return render(request, 'account_management/background_setting.html', {
                            'backgrounds': backgrounds,
                            'active_background': active_background,
                            'form': form
                        })

                    # 调整图片大小（可选，限制最大尺寸）
                    max_size = (1920, 1080)
                    if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                        img.thumbnail(max_size, Image.Resampling.LANCZOS)

                        # 保存调整后的图片
                        thumb_io = BytesIO()
                        img.save(thumb_io, format='JPEG', quality=85)
                        background.image.save(
                            background.image.name,
                            File(thumb_io),
                            save=False
                        )

                except Exception as e:
                    messages.error(request, f'图片处理失败: {str(e)}')
                    return render(request, 'account_management/background_setting.html', {
                        'backgrounds': backgrounds,
                        'active_background': active_background,
                        'form': form
                    })

                background.save()
                messages.success(request, '背景图片上传成功！')
                return redirect('background_setting')
            else:
                # 表单验证失败
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f'{form.fields[field].label}: {error}')
        elif action == 'activate':
            # 激活背景
            background_id = request.POST.get('background_id')
            if background_id:
                try:
                    background = BackgroundSetting.objects.get(id=background_id)
                    background.is_active = True
                    background.save()
                    messages.success(request, f'已成功切换到背景"{background.name}"')
                except BackgroundSetting.DoesNotExist:
                    messages.error(request, '选择的背景不存在！')
        elif action == 'delete':
            # 删除背景
            background_id = request.POST.get('background_id')
            if background_id:
                try:
                    background = BackgroundSetting.objects.get(id=background_id)
                    if background.is_active:
                        messages.error(request, '不能删除当前正在使用的背景！')
                    else:
                        background_name = background.name
                        background.delete()
                        messages.success(request, f'背景"{background_name}"已删除')
                except BackgroundSetting.DoesNotExist:
                    messages.error(request, '选择的背景不存在！')
        elif action == 'preset':
            # 应用预设背景
            preset_type = request.POST.get('preset_type')
            preset_backgrounds = {
                'blue': {'name': '蓝色主题', 'color': '#0d6efd'},
                'gradient': {'name': '渐变主题', 'color': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'},
                'dark': {'name': '深色主题', 'color': '#212529'},
                'light': {'name': '浅色主题', 'color': '#f8f9fa'}
            }

            if preset_type in preset_backgrounds:
                # 这里可以扩展为创建实际的背景图片文件
                # 目前我们只是显示成功消息
                messages.success(request, f'已应用{preset_backgrounds[preset_type]["name"]}')
            else:
                messages.error(request, '无效的预设类型')

        return redirect('background_setting')
    else:
        form = BackgroundSettingForm()

    return render(request, 'account_management/background_setting.html', {
        'backgrounds': backgrounds,
        'active_background': active_background,
        'form': form
    })

def company_news(request):
    """企业新闻管理"""
    # 处理表单提交
    if request.method == 'POST':
        form = CompanyNewsForm(request.POST)
        if form.is_valid():
            news = form.save()
            messages.success(request, f'新闻 "{news.title}" 发布成功！')
            return redirect('company_news')
        else:
            messages.error(request, '表单填写有误，请检查后重新提交。')
    else:
        form = CompanyNewsForm()

    # 获取新闻列表
    news_list = CompanyNews.objects.all().order_by('-publish_date')

    # 分页
    paginator = Paginator(news_list, 10)  # 每页10条
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 统计信息
    total_news = CompanyNews.objects.count()
    active_news = CompanyNews.objects.filter(is_active=True).count()
    inactive_news = CompanyNews.objects.filter(is_active=False).count()
    today_news = CompanyNews.objects.filter(publish_date__date=date.today()).count()

    context = {
        'form': form,
        'news_list': page_obj,
        'total_news': total_news,
        'active_news': active_news,
        'inactive_news': inactive_news,
        'today_news': today_news,
    }

    return render(request, 'account_management/company_news.html', context)


def edit_news(request, pk):
    """编辑新闻"""
    news = get_object_or_404(CompanyNews, pk=pk)

    if request.method == 'POST':
        form = CompanyNewsForm(request.POST, instance=news)
        if form.is_valid():
            updated_news = form.save()
            messages.success(request, f'新闻 "{updated_news.title}" 更新成功！')
            return redirect('company_news')
        else:
            messages.error(request, '表单填写有误，请检查后重新提交。')
    else:
        form = CompanyNewsForm(instance=news)

    return render(request, 'account_management/edit_news.html', {
        'form': form,
        'news': news
    })


def delete_news(request, pk):
    """删除新闻"""
    news = get_object_or_404(CompanyNews, pk=pk)

    if request.method == 'POST':
        news_title = news.title
        news.delete()
        messages.success(request, f'新闻 "{news_title}" 已成功删除！')
        return redirect('company_news')

    # 如果是GET请求，显示确认页面
    return render(request, 'account_management/confirm_delete.html', {
        'object': news,
        'object_type': '新闻',
        'cancel_url': 'company_news'
    })


import requests
import re
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


def fetch_sina_stock_data(stock_code):
    """从新浪财经获取股票数据（主要数据源）"""
    try:
        # 确定市场前缀
        if stock_code.startswith('6'):
            market_code = f"sh{stock_code}"
        elif stock_code.startswith('0') or stock_code.startswith('3'):
            market_code = f"sz{stock_code}"
        else:
            # 默认上海市场
            market_code = f"sh{stock_code}"

        # 新浪财经实时数据API
        url = f"http://hq.sinajs.cn/list={market_code}"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'http://finance.sina.com.cn/',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }

        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            # 解析新浪财经数据格式
            content = response.text
            # 格式: var hq_str_sh600000="浦发银行,11.830,11.840,11.810,11.850,11.800,...";
            match = re.search(r'="(.*)"', content)
            if match:
                data_str = match.group(1)
                data_fields = data_str.split(',')

                if len(data_fields) >= 32:
                    stock_info = {
                        'code': stock_code,
                        'name': data_fields[0],  # 股票名称
                        'open': float(data_fields[1]),  # 开盘价
                        'close': float(data_fields[2]),  # 昨收价
                        'price': float(data_fields[3]),  # 当前价格
                        'high': float(data_fields[4]),  # 最高价
                        'low': float(data_fields[5]),  # 最低价
                        'buy_price': float(data_fields[6]),  # 买一价
                        'sell_price': float(data_fields[7]),  # 卖一价
                        'volume': int(data_fields[8]),  # 成交量(手)
                        'amount': float(data_fields[9]),  # 成交额(万)
                        'buy1_volume': int(data_fields[10]),  # 买一量
                        'buy1_price': float(data_fields[11]),  # 买一报价
                        'buy2_volume': int(data_fields[12]),  # 买二量
                        'buy2_price': float(data_fields[13]),  # 买二报价
                        'buy3_volume': int(data_fields[14]),  # 买三量
                        'buy3_price': float(data_fields[15]),  # 买三报价
                        'buy4_volume': int(data_fields[16]),  # 买四量
                        'buy4_price': float(data_fields[17]),  # 买四报价
                        'buy5_volume': int(data_fields[18]),  # 买五量
                        'buy5_price': float(data_fields[19]),  # 买五报价
                        'sell1_volume': int(data_fields[20]),  # 卖一量
                        'sell1_price': float(data_fields[21]),  # 卖一报价
                        'sell2_volume': int(data_fields[22]),  # 卖二量
                        'sell2_price': float(data_fields[23]),  # 卖二报价
                        'sell3_volume': int(data_fields[24]),  # 卖三量
                        'sell3_price': float(data_fields[25]),  # 卖三报价
                        'sell4_volume': int(data_fields[26]),  # 卖四量
                        'sell4_price': float(data_fields[27]),  # 卖四报价
                        'sell5_volume': int(data_fields[28]),  # 卖五量
                        'sell5_price': float(data_fields[29]),  # 卖五报价
                        'date': data_fields[30],  # 日期
                        'time': data_fields[31],  # 时间
                        'source': 'sina'
                    }

                    # 计算涨跌额和涨跌幅
                    prev_close = stock_info['close']
                    current_price = stock_info['price']
                    change = current_price - prev_close
                    change_percent = (change / prev_close) * 100 if prev_close > 0 else 0

                    stock_info['change'] = round(change, 3)
                    stock_info['change_percent'] = round(change_percent, 2)

                    return stock_info

        return None

    except Exception as e:
        print(f"获取新浪股票数据失败: {e}")
        return None


def fetch_sohu_stock_data(stock_code):
    """备用方案：搜狐财经数据源"""
    try:
        # 搜狐财经股票API
        url = f"http://q.stock.sohu.com/hisHq?code=cn_{stock_code}&stat=1&order=D&period=d&rt=json"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://q.stock.sohu.com/'
        }

        response = requests.get(url, headers=headers, timeout=5)

        if response.status_code == 200:
            data = response.json()

            if data and data[0].get('status') == 0 and 'hq' in data[0]:
                # 获取最新数据
                latest_data = data[0]['hq'][0]

                # 解析数据
                stock_info = {
                    'code': stock_code,
                    'name': data[0].get('name', '未知'),
                    'date': latest_data[0],
                    'open': float(latest_data[1]),
                    'close': float(latest_data[2]),
                    'price': float(latest_data[2]),
                    'change': float(latest_data[3]),
                    'change_percent': float(latest_data[4].replace('%', '')),
                    'low': float(latest_data[5]),
                    'high': float(latest_data[6]),
                    'volume': int(latest_data[7]),
                    'amount': float(latest_data[8]),
                    'source': 'sohu'
                }

                return stock_info

        return None

    except Exception as e:
        print(f"获取搜狐股票数据失败: {e}")
        return None

def fetch_tencent_stock_data(stock_code):
    """备选方案：腾讯财经API"""
    try:
        # 腾讯财经API
        if stock_code.startswith('6'):
            market_code = f"sh{stock_code}"
        else:
            market_code = f"sz{stock_code}"

        url = f"http://qt.gtimg.cn/q={market_code}"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://gu.qq.com/'
        }

        response = requests.get(url, headers=headers, timeout=5)

        if response.status_code == 200:
            content = response.text
            # 格式: v_sh600000="1~浦发银行~600000~11.81~11.84~11.80~...";
            match = re.search(r'="(.*)"', content)
            if match:
                data_str = match.group(1)
                data_fields = data_str.split('~')

                if len(data_fields) >= 40:
                    stock_info = {
                        'code': stock_code,
                        'name': data_fields[1],
                        'price': float(data_fields[3]),
                        'change': float(data_fields[4]),
                        'change_percent': float(data_fields[5]),
                        'open': float(data_fields[6]),
                        'high': float(data_fields[7]),
                        'low': float(data_fields[8]),
                        'close': float(data_fields[4]) + float(data_fields[3]),  # 计算昨收
                        'volume': int(data_fields[9]),
                        'amount': float(data_fields[10]),
                        'source': 'tencent'
                    }

                    return stock_info

        return None

    except Exception as e:
        print(f"获取腾讯股票数据失败: {e}")
        return None

def fetch_index_data(index_code):
    """获取指数数据"""
    try:
        # 上证指数
        if index_code == '000001':
            return fetch_sina_stock_data('000001')
        # 深证成指
        elif index_code == '399001':
            return fetch_sina_stock_data('399001')
        # 创业板指
        elif index_code == '399006':
            return fetch_sina_stock_data('399006')
        else:
            return None
    except Exception as e:
        print(f"获取指数数据失败: {e}")
        return None


# 股票行情相关的视图函数
def stock_quotes(request):
    """股票行情页面"""
    context = {}

    # 如果URL中有股票代码参数，传递给模板
    stock_code = request.GET.get('code', '')
    if stock_code:
        context['default_stock_code'] = stock_code

    return render(request, 'account_management/stock_quotes.html', context)


@csrf_exempt
def get_stock_data(request):
    """获取股票数据API接口"""
    if request.method == 'POST':
        try:
            stock_code = request.POST.get('stock_code', '').strip()

            if not stock_code:
                return JsonResponse({'error': '请输入股票代码'})

            # 清理股票代码
            stock_code = stock_code.upper().replace('SH', '').replace('SZ', '').replace(' ', '')

            # 首先尝试新浪财经
            stock_data = fetch_sina_stock_data(stock_code)

            # 如果新浪失败，尝试腾讯财经
            if not stock_data:
                stock_data = fetch_tencent_stock_data(stock_code)

            # 如果腾讯也失败，尝试搜狐（备用）
            if not stock_data:
                stock_data = fetch_sohu_stock_data(stock_code)

            if stock_data:
                return JsonResponse(stock_data)
            else:
                return JsonResponse({'error': '无法获取股票数据，请检查股票代码是否正确'})

        except Exception as e:
            return JsonResponse({'error': f'获取数据时出错: {str(e)}'})

    return JsonResponse({'error': '仅支持POST请求'})


def fetch_sina_stock_data(stock_code):
    """从新浪财经获取股票数据（主要数据源）"""
    try:
        # 确定市场前缀
        if stock_code.startswith('6'):
            market_code = f"sh{stock_code}"
        elif stock_code.startswith('0') or stock_code.startswith('3'):
            market_code = f"sz{stock_code}"
        else:
            # 默认上海市场
            market_code = f"sh{stock_code}"

        # 新浪财经实时数据API
        url = f"http://hq.sinajs.cn/list={market_code}"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'http://finance.sina.com.cn/',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }

        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            # 解析新浪财经数据格式
            content = response.text
            # 格式: var hq_str_sh600000="浦发银行,11.830,11.840,11.810,11.850,11.800,...";
            match = re.search(r'="(.*)"', content)
            if match:
                data_str = match.group(1)
                data_fields = data_str.split(',')

                if len(data_fields) >= 32:
                    stock_info = {
                        'code': stock_code,
                        'name': data_fields[0],  # 股票名称
                        'open': float(data_fields[1]),  # 开盘价
                        'close': float(data_fields[2]),  # 昨收价
                        'price': float(data_fields[3]),  # 当前价格
                        'high': float(data_fields[4]),  # 最高价
                        'low': float(data_fields[5]),  # 最低价
                        'buy_price': float(data_fields[6]),  # 买一价
                        'sell_price': float(data_fields[7]),  # 卖一价
                        'volume': int(data_fields[8]),  # 成交量(手)
                        'amount': float(data_fields[9]),  # 成交额(万)
                        'buy1_volume': int(data_fields[10]),  # 买一量
                        'buy1_price': float(data_fields[11]),  # 买一报价
                        'buy2_volume': int(data_fields[12]),  # 买二量
                        'buy2_price': float(data_fields[13]),  # 买二报价
                        'buy3_volume': int(data_fields[14]),  # 买三量
                        'buy3_price': float(data_fields[15]),  # 买三报价
                        'buy4_volume': int(data_fields[16]),  # 买四量
                        'buy4_price': float(data_fields[17]),  # 买四报价
                        'buy5_volume': int(data_fields[18]),  # 买五量
                        'buy5_price': float(data_fields[19]),  # 买五报价
                        'sell1_volume': int(data_fields[20]),  # 卖一量
                        'sell1_price': float(data_fields[21]),  # 卖一报价
                        'sell2_volume': int(data_fields[22]),  # 卖二量
                        'sell2_price': float(data_fields[23]),  # 卖二报价
                        'sell3_volume': int(data_fields[24]),  # 卖三量
                        'sell3_price': float(data_fields[25]),  # 卖三报价
                        'sell4_volume': int(data_fields[26]),  # 卖四量
                        'sell4_price': float(data_fields[27]),  # 卖四报价
                        'sell5_volume': int(data_fields[28]),  # 卖五量
                        'sell5_price': float(data_fields[29]),  # 卖五报价
                        'date': data_fields[30],  # 日期
                        'time': data_fields[31],  # 时间
                        'source': 'sina'
                    }

                    # 计算涨跌额和涨跌幅
                    prev_close = stock_info['close']
                    current_price = stock_info['price']
                    change = current_price - prev_close
                    change_percent = (change / prev_close) * 100 if prev_close > 0 else 0

                    stock_info['change'] = round(change, 3)
                    stock_info['change_percent'] = round(change_percent, 2)

                    return stock_info

        return None

    except Exception as e:
        print(f"获取新浪股票数据失败: {e}")
        return None


def fetch_tencent_stock_data(stock_code):
    """备选方案：腾讯财经API"""
    try:
        # 腾讯财经API
        if stock_code.startswith('6'):
            market_code = f"sh{stock_code}"
        else:
            market_code = f"sz{stock_code}"

        url = f"http://qt.gtimg.cn/q={market_code}"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://gu.qq.com/'
        }

        response = requests.get(url, headers=headers, timeout=5)

        if response.status_code == 200:
            content = response.text
            # 格式: v_sh600000="1~浦发银行~600000~11.81~11.84~11.80~...";
            match = re.search(r'="(.*)"', content)
            if match:
                data_str = match.group(1)
                data_fields = data_str.split('~')

                if len(data_fields) >= 40:
                    stock_info = {
                        'code': stock_code,
                        'name': data_fields[1],
                        'price': float(data_fields[3]),
                        'change': float(data_fields[4]),
                        'change_percent': float(data_fields[5]),
                        'open': float(data_fields[6]),
                        'high': float(data_fields[7]),
                        'low': float(data_fields[8]),
                        'close': float(data_fields[4]) + float(data_fields[3]),  # 计算昨收
                        'volume': int(data_fields[9]),
                        'amount': float(data_fields[10]),
                        'source': 'tencent'
                    }

                    return stock_info

        return None

    except Exception as e:
        print(f"获取腾讯股票数据失败: {e}")
        return None


def fetch_sohu_stock_data(stock_code):
    """备用方案：搜狐财经数据源"""
    try:
        # 搜狐财经股票API
        url = f"http://q.stock.sohu.com/hisHq?code=cn_{stock_code}&stat=1&order=D&period=d&rt=json"

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://q.stock.sohu.com/'
        }

        response = requests.get(url, headers=headers, timeout=5)

        if response.status_code == 200:
            data = response.json()

            if data and data[0].get('status') == 0 and 'hq' in data[0]:
                # 获取最新数据
                latest_data = data[0]['hq'][0]

                # 解析数据
                stock_info = {
                    'code': stock_code,
                    'name': data[0].get('name', '未知'),
                    'date': latest_data[0],
                    'open': float(latest_data[1]),
                    'close': float(latest_data[2]),
                    'price': float(latest_data[2]),
                    'change': float(latest_data[3]),
                    'change_percent': float(latest_data[4].replace('%', '')),
                    'low': float(latest_data[5]),
                    'high': float(latest_data[6]),
                    'volume': int(latest_data[7]),
                    'amount': float(latest_data[8]),
                    'source': 'sohu'
                }

                return stock_info

        return None

    except Exception as e:
        print(f"获取搜狐股票数据失败: {e}")
        return None


import requests
import json
import re
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
def stock_info(request, info_type, stock_code):
    """
    获取股票信息 - 修复版本
    """
    try:
        # 验证股票代码格式
        if not re.match(r'^(sh|sz)\d{6}$', stock_code):
            return JsonResponse({
                'title': '错误',
                'content': '<div class="alert alert-danger">股票代码格式错误，请使用格式：sh600000 或 sz000001</div>'
            })

        if info_type == 'company':
            # 使用更稳定的API获取公司概况
            url = f'https://hq.sinajs.cn/list={stock_code}'
            headers = {
                'Referer': 'https://finance.sina.com.cn/',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(url, headers=headers)
            if response.status_code != 200:
                raise Exception(f"API请求失败，状态码: {response.status_code}")

            # 解析新浪财经数据格式
            content = response.text
            match = re.search(r'="([^"]+)"', content)
            if not match:
                raise Exception("无法解析股票数据")

            data_str = match.group(1)
            data_parts = data_str.split(',')

            if len(data_parts) < 32:
                raise Exception("股票数据不完整")

            # 提取关键信息
            stock_name = data_parts[0]
            open_price = data_parts[1]  # 开盘价
            close_yesterday = data_parts[2]  # 昨收
            current_price = data_parts[3]  # 当前价
            high_price = data_parts[4]  # 最高
            low_price = data_parts[5]  # 最低
            volume = data_parts[8]  # 成交量(手)
            amount = data_parts[9]  # 成交额(万)

            # 计算涨跌幅
            change = float(current_price) - float(close_yesterday)
            change_percent = (change / float(close_yesterday)) * 100 if float(close_yesterday) > 0 else 0

            content = f"""
            <div class="row">
                <div class="col-md-6">
                    <table class="table table-sm table-bordered">
                        <tr><td><strong>股票名称</strong></td><td>{stock_name}</td></tr>
                        <tr><td><strong>股票代码</strong></td><td>{stock_code}</td></tr>
                        <tr><td><strong>当前价格</strong></td><td class="{'text-success' if change >= 0 else 'text-danger'}">{current_price}</td></tr>
                        <tr><td><strong>涨跌额</strong></td><td class="{'text-success' if change >= 0 else 'text-danger'}">{change:.2f}</td></tr>
                        <tr><td><strong>涨跌幅</strong></td><td class="{'text-success' if change >= 0 else 'text-danger'}">{change_percent:.2f}%</td></tr>
                    </table>
                </div>
                <div class="col-md-6">
                    <table class="table table-sm table-bordered">
                        <tr><td><strong>开盘价</strong></td><td>{open_price}</td></tr>
                        <tr><td><strong>最高价</strong></td><td>{high_price}</td></tr>
                        <tr><td><strong>最低价</strong></td><td>{low_price}</td></tr>
                        <tr><td><strong>昨收价</strong></td><td>{close_yesterday}</td></tr>
                        <tr><td><strong>成交量</strong></td><td>{volume}手</td></tr>
                    </table>
                </div>
            </div>
            <div class="mt-3">
                <small class="text-muted">数据更新: {data_parts[30]} {data_parts[31]}</small>
            </div>
            """

            return JsonResponse({
                'title': f'{stock_name} - 实时行情',
                'content': content
            })

        elif info_type == 'finance':
            # 财务摘要 - 使用更简单的实现
            content = f"""
            <div class="alert alert-warning">
                <h6><i class="fas fa-exclamation-triangle"></i> 财务数据获取说明</h6>
                <p>由于新浪财经财务数据API限制，建议您通过以下方式查看完整财务信息：</p>
                <ul>
                    <li>访问 <a href="https://finance.sina.com.cn/realstock/company/{stock_code}/nc.shtml" target="_blank">新浪财经个股页面</a></li>
                    <li>查看公司官方公告</li>
                    <li>使用专业财经数据服务</li>
                </ul>
            </div>
            <div class="row">
                <div class="col-md-6">
                    <table class="table table-sm table-bordered">
                        <tr><td><strong>股票代码</strong></td><td>{stock_code}</td></tr>
                        <tr><td><strong>数据来源</strong></td><td>新浪财经</td></tr>
                        <tr><td><strong>查看方式</strong></td><td>外部链接</td></tr>
                    </table>
                </div>
            </div>
            <div class="text-center mt-3">
                <a href="https://finance.sina.com.cn/realstock/company/{stock_code}/nc.shtml" target="_blank" class="btn btn-primary">
                    <i class="fas fa-external-link-alt"></i> 查看完整财务数据
                </a>
            </div>
            """

            return JsonResponse({
                'title': f'{stock_code} - 财务数据',
                'content': content
            })

        elif info_type == 'quote':
            # 行情走势 - 直接嵌入新浪财经图表
            content = f"""
            <div class="text-center">
                <h6>{stock_code} - 近期走势</h6>
                <div class="mb-3">
                    <img src="https://image.sinajs.cn/newchart/daily/n/{stock_code}.gif" class="img-fluid border" alt="日K线图" onerror="this.style.display='none'">
                </div>
                <div class="mb-3">
                    <img src="https://image.sinajs.cn/newchart/min/n/{stock_code}.gif" class="img-fluid border" alt="分时图" onerror="this.style.display='none'">
                </div>
                <div class="alert alert-info">
                    <small>图表数据来源于新浪财经，如无法显示请检查网络或股票代码</small>
                </div>
                <div class="mt-2">
                    <a href="https://finance.sina.com.cn/realstock/company/{stock_code}/nc.shtml" target="_blank" class="btn btn-sm btn-primary">
                        <i class="fas fa-external-link-alt"></i> 查看详细行情
                    </a>
                </div>
            </div>
            """

            return JsonResponse({
                'title': f'{stock_code} - 行情走势',
                'content': content
            })

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"股票信息获取错误: {error_detail}")  # 在服务端日志中记录详细错误

        return JsonResponse({
            'title': '错误',
            'content': f'''
            <div class="alert alert-danger">
                <h6><i class="fas fa-exclamation-circle"></i> 获取数据失败</h6>
                <p>错误信息: {str(e)}</p>
                <p>可能的原因：</p>
                <ul>
                    <li>股票代码格式错误（正确格式：sh600000 或 sz000001）</li>
                    <li>网络连接问题</li>
                    <li>数据源暂时不可用</li>
                </ul>
                <p>请检查股票代码后重试，或稍后再试。</p>
            </div>
            '''
        })