FROM python:3.12-slim

# 安全加固：
# 1. 安装 Debian 已发布的安全补丁（基础镜像发布后才修复的漏洞，比如 OpenSSL）
# 2. 删掉 pip：应用只用标准库，运行时用不到 pip，删掉就少一批要修的漏洞
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && python -m pip uninstall -y pip

WORKDIR /app
COPY app.py recipes.json translations.json ./
COPY static ./static

# 3. 不用 root 运行（端口 8080 > 1024，普通用户就能监听）
USER 10001

EXPOSE 8080
CMD ["python", "app.py"]
