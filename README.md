# 🚀 AI 模拟面试系统 (AI Mock Interview Agent)

基于 FastAPI 和 DeepSeek 大模型构建的智能模拟面试平台。本系统能够根据用户的真实简历和目标岗位要求（JD），动态生成针对性的面试题，并对用户的回答进行多维度智能评分与深度点评。

## ✨ 核心功能

* 🎯 **个性化题库生成**：结合候选人简历与目标岗位 JD，支持生成技术一面、项目面、HR面等多种场景的定制化面试题。
* 🤖 **智能多维度评估**：内置资深面试官 Prompt，对用户的回答进行精准打分（0-100分），并结构化输出：**回答优点**、**不足之处**、**改进建议**及**标准参考答案**。
* 📂 **历史记录追踪**：自带轻量级本地数据库（SQLite），自动沉淀每一次问答记录，方便复盘和追踪面试能力的成长轨迹。
* ⚡ **开箱即用的极简 UI**：采用原生 HTML/CSS/JS 编写的单文件前端界面，无需复杂构建，前后端无缝联调。

## 🛠️ 技术栈

* **后端框架**：Python 3, FastAPI, Uvicorn
* **大语言模型**：DeepSeek API
* **数据存储**：SQLite3
* **数据校验**：Pydantic
* **前端界面**：纯原生 HTML5 + CSS3 + JavaScript (Fetch API)

## 🚀 快速启动

### 1. 克隆项目
```bash
git clone [https://github.com/你的用户名/ai-interview-system.git](https://github.com/你的用户名/ai-interview-system.git)
cd ai-interview-system
```

### 2. 安装依赖环境
建议在虚拟环境中运行：
```bash
pip install -r requirements.txt
```

### 3. 配置环境变量
由于保护隐私，代码库中不包含 `.env` 文件。请在项目根目录下手动创建一个 `.env` 文件，并填入你的 DeepSeek API Key：
```env
DEEPSEEK_API_KEY=your_api_key_here
```

### 4. 启动服务
```bash
uvicorn main:app --reload
```
服务启动后，在浏览器中访问 `http://127.0.0.1:8000` 即可开启你的 AI 模拟面试之旅！

## 💡 接口文档
得益于 FastAPI 的特性，启动服务后可直接访问自动生成的交互式 API 文档：
* Swagger UI: `http://127.0.0.1:8000/docs`
* ReDoc: `http://127.0.0.1:8000/redoc`
