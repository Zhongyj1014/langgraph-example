# 1. 激活虚拟环境 (如果您还没有激活)

source venv/bin/activate

# 2. 安装项目依赖

pip install -r requirements.txt

# 3. 安装 LangGraph CLI (用于启动服务)

pip install langgraph-cli

# 4.安装额外的组件来启动内存中的（in-memory）开发服务器。

pip install -U "langgraph-cli[inmem]"

# 5.启动服务

langgraph dev --no-browser
