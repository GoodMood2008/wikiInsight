# 以 CGSL 基础镜像为起点
FROM openans-release-docker.artsz.zte.com.cn/cgsl:V6.06.08B4

USER root

# 1. 安装基础依赖
RUN microdnf install -y \
    tar unzip curl vi iputils \
    gzip \
    sqlite sqlite-devel \
    gcc make zlib-devel openssl-devel libffi-devel bzip2-devel xz-devel \
    graphviz \
    tzdata \
    git \
    && microdnf clean all

# 2. 配置时区
RUN ln -snf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone

ENV LANG C.UTF-8

# 3. 安装 Node.js。制品库密钥由构建参数传入，不写入仓库。
ARG ARTIFACTORY_API_KEY=""
ARG NODE_URL="https://artsz.zte.com.cn/artifactory/openans-release-generic/ci_tools/nodejs/v22.12.0/node-v22.12.0-linux-x64.tar.xz"
RUN curl -k ${ARTIFACTORY_API_KEY:+-H "X-JFrog-Art-Api: ${ARTIFACTORY_API_KEY}"} \
    -O "${NODE_URL}" && \
    tar -xf node-v22.12.0-linux-x64.tar.xz && \
    rm node-v22.12.0-linux-x64.tar.xz && \
    mv node-v22.12.0-linux-x64 /opt/ && \
    echo 'export PATH="/opt/node-v22.12.0-linux-x64/bin:$PATH"' >> /etc/profile && \
    . /etc/profile && \
    npm config set registry https://artsz.zte.com.cn/artifactory/api/npm/public-npm-virtual/ && \
    node -v && npm -v
ENV PATH="/opt/node-v22.12.0-linux-x64/bin:${PATH}"

# 4. 安装前端
WORKDIR /app/front_end
COPY front_end/package.json front_end/package-lock.json ./
RUN npm install --legacy-peer-deps
COPY front_end/ ./

# 5. 安装后端 Python 环境
RUN mkdir -p /root/.pip
COPY pip.conf /root/.pip/pip.conf
ARG PYTHON_URL="https://artsz.zte.com.cn/artifactory/openans-release-generic/ci_tools/python/Python-3.11.7.tar.xz"
COPY back_end/requirements.txt /app/back_end/requirements.txt
RUN curl -k ${ARTIFACTORY_API_KEY:+-H "X-JFrog-Art-Api: ${ARTIFACTORY_API_KEY}"} \
    -O "${PYTHON_URL}" && \
    mkdir -p /tmp/python_build && \
    tar xvJf Python-3.11.7.tar.xz -C /tmp/python_build && \
    cd /tmp/python_build/Python-3.11.7 && \
    ./configure --prefix=/usr/local/python3.11 --enable-optimizations --with-sqlite3 && \
    make -j$(nproc) && \
    make install && \
    /usr/local/python3.11/bin/python3 -m venv /root/agent_venv && \
    /root/agent_venv/bin/pip install --upgrade pip && \
    /root/agent_venv/bin/pip install --no-cache-dir -r /app/back_end/requirements.txt && \
    rm -rf Python-3.11.7.tar.xz /tmp/python_build ~/.cache/pip

ENV PATH="/root/agent_venv/bin:${PATH}"

# 6. 复制应用代码并设置权限
WORKDIR /app
COPY back_end/ ./back_end/
COPY config/ ./config/
COPY scripts/ ./scripts/
COPY rg /usr/bin/rg
COPY rotate_logs.sh ./
COPY start_docker.sh ./
COPY make_docker.sh ./
RUN chmod +x /usr/bin/rg *.sh scripts/*.sh && \
    mkdir -p /app/workspace && chmod 777 /app/workspace

# 7. Skill 定义随镜像发布；data/ 与 provider/ 通过 volume 挂载持久化
COPY .langchain_agentx/skills/ /app/.langchain_agentx/skills/
RUN mkdir -p /app/.langchain_agentx/data /app/.langchain_agentx/provider /app/.langchain_agentx/agents \
    /app/.wiki_insight

# 8. 暴露端口：后端 9300，前端 3005
EXPOSE 9300 3005

# 9. 启动应用
WORKDIR /app
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
CMD ["./start_docker.sh"]
