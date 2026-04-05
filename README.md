# 股票账户管理系统 (Stock Account Management)

一个基于 Django 的股票账户管理系统，用于管理股票持有人信息、企业新闻、背景设置等功能。

## 功能特性

- **股票持有人管理**: 添加、编辑、删除、查看持有人信息
- **数据导入导出**: 支持 Excel 数据导入和 Word 文档导出
- **数据可视化**: 生成持有比例图表
- **企业新闻管理**: 发布和管理企业新闻
- **背景设置**: 自定义系统背景图片
- **股票行情**: 查看实时股票数据

## 技术栈

- **后端**: Django 4.2+
- **数据库**: SQLite (开发) / MySQL (生产)
- **前端**: HTML + CSS + JavaScript
- **Python**: 3.8+

## 本地开发环境搭建

### 1. 克隆项目

```bash
git clone https://github.com/yourusername/StockAccountManagement.git
cd StockAccountManagement
```

### 2. 创建虚拟环境

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 数据库迁移

```bash
python manage.py migrate
```

### 5. 创建超级用户

```bash
python manage.py createsuperuser
```

### 6. 收集静态文件

```bash
python manage.py collectstatic
```

### 7. 运行开发服务器

```bash
python manage.py runserver
```

访问 http://127.0.0.1:8000/ 查看应用。

## 生产环境部署

### 部署到 PythonAnywhere

1. 注册 [PythonAnywhere](https://www.pythonanywhere.com/) 账号
2. 上传代码或使用 Git 克隆
3. 创建虚拟环境并安装依赖
4. 配置 WSGI 文件
5. 设置静态文件和媒体文件路径
6. 配置数据库

详细步骤请参考部署文档。

## 项目结构

```
StockAccountManagement/
├── account_management/      # 主应用
│   ├── templates/          # HTML 模板
│   ├── migrations/         # 数据库迁移
│   ├── models.py           # 数据模型
│   ├── views.py            # 视图函数
│   ├── urls.py             # URL 路由
│   └── ...
├── StockAccountManagement/  # 项目配置
│   ├── settings.py         # 项目设置
│   ├── urls.py             # 根路由
│   └── wsgi.py             # WSGI 配置
├── static/                 # 静态文件
├── media/                  # 媒体文件上传目录
├── manage.py               # Django 管理脚本
├── requirements.txt        # 依赖列表
└── README.md               # 项目说明
```

## 环境变量配置

创建 `.env` 文件配置以下环境变量：

```env
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=your-domain.com
```

## 许可证

MIT License

## 联系方式

- 公司名称: 云维管理有限公司
- 电话: 400-8888-8888
- 邮箱: ynnt@ynnt.com
