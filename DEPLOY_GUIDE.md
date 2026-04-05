# 股票账户管理系统 - 部署指南

本文档详细介绍如何将项目部署到 GitHub 和 PythonAnywhere。

---

## 第一部分：项目整理与 GitHub 部署

### 步骤 1：初始化 Git 仓库

打开 PowerShell，进入项目目录：

```powershell
cd "C:\开发程序\StockAccountManagement"
```

初始化 Git 仓库：

```powershell
git init
```

### 步骤 2：配置 Git 用户信息（如果尚未配置）

```powershell
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的GitHub邮箱"
```

### 步骤 3：添加文件到暂存区

```powershell
git add .
```

### 步骤 4：提交更改

```powershell
git commit -m "Initial commit: Stock Account Management System"
```

### 步骤 5：在 GitHub 创建仓库

1. 访问 https://github.com/new
2. 输入仓库名称：`StockAccountManagement`
3. 选择公开或私有
4. 不要勾选 "Initialize this repository with a README"（因为我们已经有 README.md）
5. 点击 "Create repository"

### 步骤 6：连接本地仓库到 GitHub

```powershell
git remote add origin https://github.com/你的用户名/StockAccountManagement.git
```

### 步骤 7：推送到 GitHub

```powershell
git branch -M main
git push -u origin main
```

**如果遇到推送失败，可能需要先拉取：**

```powershell
git pull origin main --rebase
git push -u origin main
```

---

## 第二部分：PythonAnywhere 部署

### 步骤 1：注册 PythonAnywhere 账号

1. 访问 https://www.pythonanywhere.com/
2. 点击 "Start running Python online in less than a minute"
3. 选择免费套餐（Free Beginner Account）
4. 完成注册并登录

### 步骤 2：打开 Bash 控制台

1. 登录后点击顶部菜单 "Consoles"
2. 点击 "Bash" 打开新的控制台

### 步骤 3：克隆 GitHub 仓库

在 Bash 控制台中执行：

```bash
cd ~
git clone https://github.com/你的用户名/StockAccountManagement.git
```

### 步骤 4：创建虚拟环境

```bash
cd ~/StockAccountManagement
python3.10 -m venv venv
source venv/bin/activate
```

### 步骤 5：安装依赖

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 步骤 6：设置环境变量

创建环境变量文件：

```bash
cd ~/StockAccountManagement
touch .env
```

编辑 `.env` 文件：

```bash
nano .env
```

添加以下内容（按 `Ctrl+O` 保存，`Ctrl+X` 退出）：

```env
DJANGO_SECRET_KEY=your-production-secret-key-here-change-this
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=你的用户名.pythonanywhere.com
```

**生成安全的 SECRET_KEY：**

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 步骤 7：数据库迁移

```bash
cd ~/StockAccountManagement
source venv/bin/activate
python manage.py migrate
```

### 步骤 8：创建超级用户

```bash
python manage.py createsuperuser
```

按提示输入用户名、邮箱和密码。

### 步骤 9：收集静态文件

```bash
python manage.py collectstatic --noinput
```

### 步骤 10：配置 Web 应用

1. 点击顶部菜单 "Web"
2. 点击 "Add a new web app"
3. 选择 "Manual configuration"
4. 选择 Python 3.10
5. 点击 "Next"

### 步骤 11：配置 WSGI 文件

1. 在 Web 配置页面，找到 "Code:" 部分
2. 点击 "WSGI configuration file" 链接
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

4. 点击 "Save" 保存

### 步骤 12：配置静态文件

在 Web 配置页面的 "Static files:" 部分，添加以下映射：

| URL | Directory |
|-----|-----------|
| `/static/` | `/home/你的用户名/StockAccountManagement/staticfiles` |
| `/media/` | `/home/你的用户名/StockAccountManagement/media` |

点击 "Enter URL" 和 "Enter path" 添加映射。

### 步骤 13：重新加载 Web 应用

点击页面顶部的绿色 "Reload" 按钮。

### 步骤 14：访问网站

访问地址：`https://你的用户名.pythonanywhere.com`

---

## 第三部分：后续更新部署

### 本地修改后推送到 GitHub

```powershell
cd "C:\开发程序\StockAccountManagement"
git add .
git commit -m "描述你的更改"
git push origin main
```

### 在 PythonAnywhere 更新代码

```bash
cd ~/StockAccountManagement
git pull origin main
source venv/bin/activate
pip install -r requirements.txt  # 如果依赖有变化
python manage.py migrate         # 如果数据库有变化
python manage.py collectstatic --noinput
```

然后在 Web 页面点击 "Reload" 重新加载应用。

---

## 第四部分：常见问题解决

### 1. 静态文件不显示

确保已运行 `collectstatic` 并正确配置了静态文件路径。

### 2. 数据库错误

检查数据库迁移是否成功：

```bash
python manage.py migrate --run-syncdb
```

### 3. 权限错误

确保文件权限正确：

```bash
chmod -R 755 ~/StockAccountManagement
```

### 4. 500 错误

查看错误日志：

1. 在 Web 配置页面点击 "Logs" 链接
2. 查看 "error.log" 和 "server.log"

### 5. 模块导入错误

确保虚拟环境已激活，并且所有依赖都已安装：

```bash
source venv/bin/activate
pip list
```

---

## 第五部分：自定义域名（可选）

### 使用自定义域名

1. 在 PythonAnywhere Web 配置页面的 "Security" 部分
2. 找到 "Force HTTPS" 选项，可以启用强制 HTTPS
3. 在 "Custom domains" 部分添加你的域名
4. 在你的域名 DNS 设置中添加 CNAME 记录指向 `你的用户名.pythonanywhere.com`

---

## 总结

完成以上步骤后，你的股票账户管理系统应该已经成功部署到 PythonAnywhere。主要访问地址为：

- **网站首页**: `https://你的用户名.pythonanywhere.com`
- **后台管理**: `https://你的用户名.pythonanywhere.com/admin`

如有问题，请查看 PythonAnywhere 的帮助文档或联系支持团队。
