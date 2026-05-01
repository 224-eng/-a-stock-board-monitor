# A股板块监控 - 服务器部署指南

## 方式一：Linux服务器直接部署（推荐）

### 1. 上传代码到服务器

```bash
# 方式A：用scp上传
scp -r C:\Users\87256\a-stock-board-monitor user@your-server-ip:/home/user/

# 方式B：用git（先推到GitHub，再在服务器拉取）
# 本地：
cd C:\Users\87256\a-stock-board-monitor
git init && git add -A && git commit -m "init"
git remote add origin https://github.com/yourname/a-stock-board-monitor.git
git push -u origin main

# 服务器：
git clone https://github.com/yourname/a-stock-board-monitor.git
```

### 2. 服务器环境配置

```bash
# SSH登录服务器
ssh user@your-server-ip

# 安装Python 3.10+（如果没有）
sudo apt update && sudo apt install -y python3 python3-pip python3-venv  # Ubuntu/Debian
# 或
sudo yum install -y python3 python3-pip  # CentOS

# 进入项目目录
cd ~/a-stock-board-monitor

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 启动应用

```bash
# 前台启动（测试用）
streamlit run app.py --server.port 8501 --server.address 0.0.0.0

# 后台启动（生产用）
nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true > streamlit.log 2>&1 &
```

### 4. 用systemd管理（开机自启）

```bash
sudo tee /etc/systemd/system/stock-monitor.service << 'EOF'
[Unit]
Description=A Stock Board Monitor
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/a-stock-board-monitor
ExecStart=/home/your-username/a-stock-board-monitor/venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=10
Environment="NO_PROXY=*"

[Install]
WantedBy=multi-user.target
EOF

# 启用并启动
sudo systemctl daemon-reload
sudo systemctl enable stock-monitor
sudo systemctl start stock-monitor

# 查看状态
sudo systemctl status stock-monitor
```

### 5. 定时自动更新数据（crontab）

```bash
# 编辑crontab
crontab -e

# 添加：每个工作日16:10自动更新数据
10 16 * * 1-5 cd /home/your-username/a-stock-board-monitor && /home/your-username/a-stock-board-monitor/venv/bin/python scripts/update_data.py >> /home/your-username/a-stock-board-monitor/logs/cron.log 2>&1
```

### 6. 防火墙放行端口

```bash
# Ubuntu/Debian
sudo ufw allow 8501

# CentOS
sudo firewall-cmd --permanent --add-port=8501/tcp
sudo firewall-cmd --reload

# 云服务器还需在安全组中放行8501端口
```

### 7. 访问

```
http://your-server-ip:8501
```

---

## 方式二：Docker部署

### 1. 创建Dockerfile

```bash
cd ~/a-stock-board-monitor
```

项目中已包含Dockerfile（见下方），直接使用。

### 2. 构建并运行

```bash
# 构建镜像
docker build -t stock-monitor .

# 运行容器
docker run -d \
  --name stock-monitor \
  -p 8501:8501 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -e NO_PROXY=* \
  --restart always \
  stock-monitor

# 查看日志
docker logs -f stock-monitor
```

### 3. 数据持久化

`data/` 和 `logs/` 目录已挂载到宿主机，容器重启不会丢失数据。

### 4. 更新代码

```bash
docker stop stock-monitor
docker rm stock-monitor
git pull
docker build -t stock-monitor .
docker run -d --name stock-monitor -p 8501:8501 \
  -v $(pwd)/data:/app/data -v $(pwd)/logs:/app/logs \
  -e NO_PROXY=* --restart always stock-monitor
```

---

## 常见问题

### Q: 端口无法访问？
1. 检查防火墙/安全组是否放行8501
2. 检查服务器是否有公网IP
3. 云服务器需在控制台配置安全组规则

### Q: 数据更新失败？
1. 检查服务器网络能否访问东方财富API：`curl -s https://push2.eastmoney.com -o /dev/null -w "%{http_code}"`
2. 如果不能访问，应用会自动降级到新浪API
3. 查看日志：`tail -f logs/app_*.log`

### Q: 如何修改端口？
```bash
streamlit run app.py --server.port 你想要的端口
```
同步修改防火墙规则。
