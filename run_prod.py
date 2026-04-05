from waitress import serve
from StockAccountManagement.wsgi import application  # 替换your_project为实际项目名

if __name__ == '__main__':
    # 在0.0.0.0监听8000端口
    serve(application, host='0.0.0.0', port=8000)