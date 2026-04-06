# 股票账户管理系统 - 完整部署指南

本文档详细介绍如何将项目从本地整理、推送到 GitHub，然后部署到 PythonAnywhere。

---

## 目录

1. [项目整理](#第一部分项目整理)
2. [GitHub 部署](#第二部分github-部署)
3. [PythonAnywhere 部署](#第三部分pythonanywhere-部署)
4. [后续更新](#第四部分后续更新)
5. [常见问题](#第五部分常见问题)

---

## 第一部分：项目整理

### 1.1 检查项目结构

确保项目结构如下：

```
StockAccountManagement/
├── account_management/          # Django 应用
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   ├── migrations/              # 数据库迁移文件
│   └── templates/               # HTML 模板
│       └── account_management/
├── StockAccountManagement/      # 项目配置
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── static/                      # 静态文件（CSS、JS、图片）
├── media/                       # 用户上传文件
├── manage.py                    # Django 管理脚本
├── requirements.txt             # Python 依赖
├── README.md                    # 项目说明
├── .gitignore                   # Git 忽略文件
└── db.sqlite3                   # SQLite 数据库（开发环境）
```

### 1.2 确认关键文件内容

#### requirements.txt
确保包含以下依赖：

```
Django>=4.2,<5.0
Pillow>=10.0.0
python-docx>=0.8.11
requests>=2.31.0
matplotlib>=3.7.0
numpy>=1.24.0
pandas>=2.0.0
openpyxl>=3.1.0
gunicorn>=21.0.0
whitenoise>=6.5.0
```

#### .gitignore
确保已忽略敏感文件和临时文件：

```
# Django
*.log
*.pot
*.pyc
__pycache__/
local_settings.py
db.sqlite3
db.sqlite3-journal
media/
staticfiles/

# Environments
.env
.venv
env/
venv/

# IDEs
.vscode/
.idea/
*.swp
```

#### settings.py 关键配置
确保生产环境配置正确：

```python
# 从环境变量读取敏感信息
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-your-secret-key-here')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

# 静态文件配置
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# 媒体文件配置
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# WhiteNoise 中间件（用于静态文件服务）
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # 添加这行
    ...
]
```

### 1.3 本地测试

在推送前，先在本地确保项目能正常运行：

```powershell
# 1. 进入项目目录
cd "C:\开发程序\StockAccountManagement"

# 2. 激活虚拟环境（如果存在）
# 如果没有虚拟环境，创建一个
python -m venv venv
venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 运行数据库迁移
python manage.py migrate

# 5. 收集静态文件
python manage.py collectstatic --noinput

# 6. 运行开发服务器
python manage.py runserver
```

访问 http://127.0.0.1:8000/ 确认网站正常运行。

---

## 第二部分：GitHub 部署

### 2.1 配置 Git 用户信息（首次使用）

打开 PowerShell，执行：

```powershell
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的GitHub邮箱"
```

### 2.2 在 GitHub 创建仓库

1. 访问 https://github.com/new
2. 输入仓库名称：`StockAccountManagement`
3. 选择 **Public**（公开）或 **Private**（私有）
4. **不要勾选** "Initialize this repository with a README"（因为本地已有）
5. 点击 **Create repository**

### 2.3 初始化本地 Git 仓库并推送

```powershell
# 1. 进入项目目录
cd "C:\开发程序\StockAccountManagement"

# 2. 初始化 Git 仓库（如果还没有）
git init

# 3. 添加所有文件到暂存区
git add .

# 4. 提交更改
git commit -m "Initial commit: Stock Account Management System"

# 5. 连接远程仓库（替换为你的用户名）
git remote add origin https://github.com/你的用户名/StockAccountManagement.git

# 6. 推送到 GitHub
git push -u origin main
```

**注意**：
- 如果是第一次推送，可能需要登录 GitHub 账号
- 如果远程仓库已有内容，先执行 `git pull origin main --rebase`

### 2.4 验证推送成功

1. 访问 `https://github.com/你的用户名/StockAccountManagement`
2. 确认所有文件都已上传
3. 确认 `.gitignore` 中的文件（如 `db.sqlite3`、`__pycache__`）没有被上传

---

## 第三部分：PythonAnywhere 部署

### 3.1 注册 PythonAnywhere 账号

1. 访问 https://www.pythonanywhere.com/
2. 点击 **"Start running Python online in less than a minute"**
3. 选择 **Free Beginner Account**（免费套餐）
4. 填写用户名、邮箱、密码完成注册
5. 登录账号

### 3.2 打开 Bash 控制台

1. 登录后点击顶部菜单 **"Consoles"**
2. 点击 **"Bash"** 打开新的控制台

### 3.3 克隆 GitHub 仓库

在 Bash 控制台中执行：

```bash
# 进入主目录
cd ~

# 克隆仓库（替换为你的用户名）
git clone https://github.com/你的用户名/StockAccountManagement.git

# 进入项目目录
cd ~/StockAccountManagement
```

### 3.4 创建虚拟环境

```bash
cd ~/StockAccountManagement

# 创建虚拟环境（使用 Python 3.10）
python3.10 -m venv venv

# 激活虚拟环境
source venv/bin/activate
```

### 3.5 安装依赖

```bash
# 升级 pip
pip install --upgrade pip

# 安装所有依赖
pip install -r requirements.txt
```

### 3.6 设置环境变量

```bash
# 创建 .env 文件
cd ~/StockAccountManagement
touch .env

# 编辑 .env 文件
nano .env
```

在编辑器中添加以下内容（按 `Ctrl+O` 保存，`Ctrl+X` 退出）：

```env
DJANGO_SECRET_KEY=your-production-secret-key-here-change-this-to-a-random-string
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=你的用户名.pythonanywhere.com
```

**生成安全的 SECRET_KEY**：

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

将生成的字符串复制到 `.env` 文件中的 `DJANGO_SECRET_KEY` 值。

### 3.7 数据库迁移

```bash
cd ~/StockAccountManagement
source venv/bin/activate

# 运行迁移
python manage.py migrate
```

### 3.8 创建超级用户

```bash
python manage.py createsuperuser
```

按提示输入：
- Username: 管理员用户名
- Email address: 邮箱地址（可选）
- Password: 密码（输入时不显示）
- Password (again): 再次输入密码

### 3.9 收集静态文件

```bash
python manage.py collectstatic --noinput
```

### 3.10 配置 Web 应用

1. 点击顶部菜单 **"Web"**
2. 点击 **"Add a new web app"**
3. 选择 **"Manual configuration"**（手动配置）
4. 选择 **Python 3.10**
5. 点击 **"Next"**

### 3.11 配置 WSGI 文件

1. 在 Web 配置页面，找到 **"Code:"** 部分
2. 点击 **"WSGI configuration file"** 链接
3. 删除文件中的所有内容，替换为以下代码：

```python
import os
import sys

# 添加项目路径
path = '/home/你的用户名/StockAccountManagement'
if path not in sys.path:
    sys.path.insert(0, path)

# 设置 Django 设置模块
os.environ['DJANGO_SETTINGS_MODULE'] = 'StockAccountManagement.settings'

# 激活虚拟环境
activate_this = '/home/你的用户名/StockAccountManagement/venv/bin/activate_this.py'
exec(open(activate_this).read(), {'__file__': activate_this})

# 获取 WSGI 应用
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

**注意**：将 `你的用户名` 替换为你的 PythonAnywhere 用户名。

4. 点击 **"Save"** 保存

### 3.12 配置静态文件

在 Web 配置页面的 **"Static files:"** 部分，添加以下映射：

| URL | Directory |
|-----|-----------|
| `/static/` | `/home/你的用户名/StockAccountManagement/staticfiles` |
| `/media/` | `/home/你的用户名/StockAccountManagement/media` |

操作步骤：
1. 点击 **"Enter URL"** 输入 `/static/`
2. 点击 **"Enter path"** 输入 `/home/你的用户名/StockAccountManagement/staticfiles`
3. 点击 **"Add new static files configuration"** 添加第二个
4. 输入 `/media/` 和 `/home/你的用户名/StockAccountManagement/media`

### 3.13 配置虚拟环境路径

在 Web 配置页面的 **"Virtualenv:"** 部分：

1. 点击 **"Enter path to a virtualenv"**
2. 输入：`/home/你的用户名/StockAccountManagement/venv`
3. 点击蓝色勾选按钮保存

### 3.14 重新加载 Web 应用

1. 点击页面顶部的绿色 **"Reload"** 按钮
2. 等待几秒钟让应用重新启动

### 3.15 访问网站

打开浏览器访问：

```
https://你的用户名.pythonanywhere.com
```

后台管理地址：

```
https://你的用户名.pythonanywhere.com/admin
```

---

## 第四部分：后续更新

### 4.1 本地修改后推送到 GitHub

```powershell
# 1. 进入项目目录
cd "C:\开发程序\StockAccountManagement"

# 2. 查看更改
git status

# 3. 添加更改的文件
git add .

# 4. 提交更改
git commit -m "描述你的更改内容"

# 5. 推送到 GitHub
git push origin main
```

### 4.2 在 PythonAnywhere 更新代码

1. 打开 PythonAnywhere 的 Bash 控制台
2. 执行以下命令：

```bash
# 进入项目目录
cd ~/StockAccountManagement

# 拉取最新代码
git pull origin main

# 激活虚拟环境
source venv/bin/activate

# 安装新依赖（如果有变化）
pip install -r requirements.txt

# 运行数据库迁移（如果有变化）
python manage.py migrate

# 重新收集静态文件
python manage.py collectstatic --noinput
```

3. 在 Web 页面点击 **"Reload"** 重新加载应用

---

## 第五部分：常见问题

### 5.1 静态文件不显示

**原因**：静态文件路径配置错误或未运行 collectstatic

**解决**：

```bash
cd ~/StockAccountManagement
source venv/bin/activate
python manage.py collectstatic --noinput
```

然后检查 Web 配置中的静态文件路径是否正确。

### 5.2 数据库错误

**原因**：数据库迁移未成功

**解决**：

```bash
cd ~/StockAccountManagement
source venv/bin/activate
python manage.py migrate --run-syncdb
```

### 5.3 500 内部服务器错误

**原因**：代码错误或配置问题

**解决**：

1. 在 Web 配置页面点击 **"Logs"** 链接
2. 查看 **error.log** 和 **server.log**
3. 根据错误信息修复问题

### 5.4 模块导入错误

**原因**：虚拟环境未激活或依赖未安装

**解决**：

```bash
cd ~/StockAccountManagement
source venv/bin/activate
pip list  # 查看已安装的包
pip install -r requirements.txt  # 重新安装依赖
```

### 5.5 权限错误

**解决**：

```bash
chmod -R 755 ~/StockAccountManagement
```

### 5.6 SECRET_KEY 错误

**原因**：环境变量未正确设置

**解决**：

1. 检查 `.env` 文件是否存在
2. 确保 `DJANGO_SECRET_KEY` 已设置
3. 重新加载 Web 应用

---

## 附录

### A. 常用命令汇总

**本地开发：**

```powershell
# 激活虚拟环境
venv\Scripts\activate

# 运行服务器
python manage.py runserver

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 收集静态文件
python manage.py collectstatic
```

**Git 操作：**

```powershell
# 查看状态
git status

# 添加文件
git add .

# 提交
git commit -m "描述"

# 推送
git push origin main

# 拉取
git pull origin main
```

**PythonAnywhere：**

```bash
# 激活虚拟环境
source venv/bin/activate

# 拉取代码
git pull origin main

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py migrate

# 收集静态文件
python manage.py collectstatic --noinput
```

### B. 文件路径参考

| 位置 | 路径 |
|------|------|
| 项目根目录 | `/home/你的用户名/StockAccountManagement` |
| 虚拟环境 | `/home/你的用户名/StockAccountManagement/venv` |
| 静态文件 | `/home/你的用户名/StockAccountManagement/staticfiles` |
| 媒体文件 | `/home/你的用户名/StockAccountManagement/media` |
| WSGI 文件 | `/var/www/你的用户名_pythonanywhere_com_wsgi.py` |

---

**完成！** 按照以上步骤操作后，你的股票账户管理系统应该已经成功部署到 PythonAnywhere。

如有问题，请查看 [PythonAnywhere 帮助文档](https://help.pythonanywhere.com/) 或联系支持团队。
