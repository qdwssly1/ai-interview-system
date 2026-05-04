import uvicorn
import json
import os
import re
import sqlite3
from datetime import datetime
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from openai import OpenAI
from pydantic import BaseModel, Field


load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_MODEL = "deepseek-v4-flash"

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)


app = FastAPI(
    title="AI 模拟面试系统",
    description="基于简历和岗位 JD 生成模拟面试题，并对用户回答进行评分和优化建议。",
    version="1.0.0"
)
DATABASE_NAME = "interview_history.db"


def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume TEXT NOT NULL,
            job_description TEXT NOT NULL,
            interview_type TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            score INTEGER NOT NULL,
            strengths TEXT,
            weaknesses TEXT,
            suggestions TEXT,
            reference_answer TEXT,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_db()


class GenerateInterviewRequest(BaseModel):
    resume: str = Field(..., description="候选人的简历内容")
    job_description: str = Field(..., description="目标岗位 JD 内容")
    interview_type: str = Field(..., description="面试类型，例如：技术一面、项目面、HR 面")
    question_count: int = Field(..., description="需要生成的面试题数量")


class InterviewQuestion(BaseModel):
    question: str = Field(..., description="面试题内容")
    question_type: str = Field(..., description="题目类型")
    difficulty: str = Field(..., description="题目难度")
    reference_points: str = Field(..., description="参考考察点")


class EvaluateAnswerRequest(BaseModel):
    question: str = Field(..., description="面试题内容")
    answer: str = Field(..., description="用户回答内容")
    job_description: str = Field(..., description="目标岗位 JD 内容")


class AnswerEvaluation(BaseModel):
    score: int = Field(..., description="评分，满分 100 分")
    strengths: str = Field(..., description="回答优点")
    weaknesses: str = Field(..., description="回答不足")
    suggestions: str = Field(..., description="优化建议")
    reference_answer: str = Field(..., description="参考回答")
class SaveHistoryRequest(BaseModel):
    resume: str = Field(..., description="候选人的简历内容")
    job_description: str = Field(..., description="目标岗位 JD 内容")
    interview_type: str = Field(..., description="面试类型")
    question: str = Field(..., description="面试题内容")
    answer: str = Field(..., description="用户回答内容")
    score: int = Field(..., description="AI 评分")
    strengths: str = Field(..., description="回答优点")
    weaknesses: str = Field(..., description="回答不足")
    suggestions: str = Field(..., description="优化建议")
    reference_answer: str = Field(..., description="参考回答")


class HistoryRecord(BaseModel):
    id: int
    resume: str
    job_description: str
    interview_type: str
    question: str
    answer: str
    score: int
    strengths: str
    weaknesses: str
    suggestions: str
    reference_answer: str
    created_at: str


def call_llm(prompt: str) -> str:
    if not DEEPSEEK_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="未配置 DeepSeek API Key，请检查 .env 文件中的 DEEPSEEK_API_KEY。"
        )

    try:
        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "你是一名资深中文后端技术面试官。请严格按照用户要求输出 JSON，不要输出多余解释。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            stream=False
        )

        return response.choices[0].message.content

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"调用 DeepSeek 大模型失败：{str(e)}"
        )


def parse_json_from_llm(content: str):
    """
    作用：
    有时候大模型会返回 ```json ... ``` 这种格式，
    这个函数负责把真正的 JSON 内容提取出来。
    """
    text = content.strip()

    text = re.sub(r"^```json", "", text)
    text = re.sub(r"^```", "", text)
    text = re.sub(r"```$", "", text)
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    array_match = re.search(r"\[.*\]", text, re.S)
    if array_match:
        return json.loads(array_match.group())

    object_match = re.search(r"\{.*\}", text, re.S)
    if object_match:
        return json.loads(object_match.group())

    raise ValueError(f"无法解析 JSON，原始内容：{content}")


@app.get("/", response_class=HTMLResponse)
def index():
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>AI 模拟面试系统</title>
    <style>
        body {
            font-family: "Microsoft YaHei", Arial, sans-serif;
            background-color: #f5f7fb;
            margin: 0;
            padding: 0;
            color: #333;
        }

        .header {
            background-color: #2f6fed;
            color: white;
            padding: 24px 40px;
        }

        .header h1 {
            margin: 0;
            font-size: 28px;
        }

        .header p {
            margin-top: 8px;
            font-size: 15px;
        }

        .container {
            width: 1100px;
            margin: 30px auto;
        }

        .card {
            background-color: white;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 24px;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
        }

        .card h2 {
            margin-top: 0;
            color: #1f3b73;
            font-size: 22px;
        }

        label {
            display: block;
            font-weight: bold;
            margin-top: 16px;
            margin-bottom: 8px;
        }

        textarea, input, select {
            width: 100%;
            box-sizing: border-box;
            padding: 12px;
            border: 1px solid #dcdfe6;
            border-radius: 8px;
            font-size: 15px;
            font-family: "Microsoft YaHei", Arial, sans-serif;
        }

        textarea {
            min-height: 120px;
            resize: vertical;
        }

        button {
            margin-top: 18px;
            background-color: #2f6fed;
            color: white;
            border: none;
            border-radius: 8px;
            padding: 12px 22px;
            font-size: 16px;
            cursor: pointer;
        }

        button:hover {
            background-color: #1f5bd8;
        }

        button:disabled {
            background-color: #9ca3af;
            cursor: not-allowed;
        }

        .question-item {
            border: 1px solid #e5e7eb;
            border-radius: 10px;
            padding: 18px;
            margin-top: 18px;
            background-color: #fafafa;
        }

        .tag {
            display: inline-block;
            background-color: #e8f0ff;
            color: #2f6fed;
            border-radius: 20px;
            padding: 4px 10px;
            margin-right: 8px;
            font-size: 13px;
        }

        .result-box {
            background-color: #f0f7ff;
            border-left: 4px solid #2f6fed;
            padding: 14px;
            margin-top: 14px;
            border-radius: 6px;
            line-height: 1.8;
        }
        .history-item {
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 16px;
    margin-top: 16px;
    background-color: #fafafa;
    line-height: 1.8;
}

.history-time {
    color: #666;
    font-size: 14px;
}

        .empty-tip {
            color: #999;
            font-size: 15px;
        }

        .loading {
            color: #2f6fed;
            font-weight: bold;
        }

        .error {
            color: #d93025;
            background-color: #fff0f0;
            padding: 12px;
            border-radius: 8px;
            border-left: 4px solid #d93025;
            margin-top: 12px;
        }
    </style>
</head>

<body>
    <div class="header">
        <h1>AI 模拟面试系统</h1>
        <p>根据个人简历和岗位 JD 生成针对性面试题，并对回答进行评分和优化建议。</p>
    </div>

    <div class="container">
        <div class="card">
            <h2>一、填写面试信息</h2>

            <label>个人简历内容</label>
            <textarea id="resume">熟悉 Python、FastAPI、MySQL，有校园外卖系统项目经验，了解接口设计和数据库设计。</textarea>

            <label>岗位 JD 内容</label>
            <textarea id="job_description">招聘 Python 后端开发实习生，要求熟悉 Python Web 开发，了解数据库、接口设计和常见后端开发流程。</textarea>

            <label>面试类型</label>
            <select id="interview_type">
                <option value="技术一面">技术一面</option>
                <option value="项目面">项目面</option>
                <option value="HR 面">HR 面</option>
                <option value="综合面">综合面</option>
            </select>

            <label>生成题目数量</label>
            <input id="question_count" type="number" value="3" min="1" max="5">

            <button id="generate_btn" onclick="generateQuestions()">生成模拟面试题</button>
        </div>

        <div class="card">
            <h2>二、模拟面试题</h2>
            <div id="questions">
                <p class="empty-tip">请先填写面试信息，然后点击“生成模拟面试题”。</p>
            </div>
        </div>
        <div class="card">
    <h2>三、历史面试记录</h2>
    <button onclick="loadHistory()">刷新历史记录</button>
    <div id="history">
        <p class="empty-tip">暂无历史记录。完成一次回答评分后，系统会自动保存记录。</p>
    </div>
</div>
    </div>

<script>
    let currentQuestions = [];

    async function generateQuestions() {
        const resume = document.getElementById("resume").value;
        const jobDescription = document.getElementById("job_description").value;
        const interviewType = document.getElementById("interview_type").value;
        const questionCount = parseInt(document.getElementById("question_count").value);
        const questionsDiv = document.getElementById("questions");
        const generateBtn = document.getElementById("generate_btn");

        if (!resume.trim()) {
            alert("请先填写个人简历内容");
            return;
        }

        if (!jobDescription.trim()) {
            alert("请先填写岗位 JD 内容");
            return;
        }

        generateBtn.disabled = true;
        generateBtn.innerText = "AI 正在生成题目...";
        questionsDiv.innerHTML = '<p class="loading">AI 正在根据简历和岗位 JD 生成面试题，请稍等...</p>';

        try {
            const response = await fetch("/interviews/generate", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    resume: resume,
                    job_description: jobDescription,
                    interview_type: interviewType,
                    question_count: questionCount
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || "生成题目失败");
            }

            const data = await response.json();
            currentQuestions = data;
            questionsDiv.innerHTML = "";

            data.forEach((item, index) => {
                const questionHtml = `
                    <div class="question-item">
                        <h3>第 ${index + 1} 题：${item.question}</h3>
                        <p>
                            <span class="tag">${item.question_type}</span>
                            <span class="tag">${item.difficulty}</span>
                        </p>
                        <p><strong>考察点：</strong>${item.reference_points}</p>

                        <label>请输入你的回答</label>
                        <textarea id="answer_${index}" placeholder="请在这里输入你的回答..."></textarea>

                        <button id="evaluate_btn_${index}" onclick="evaluateAnswer(${index})">
                            提交回答并获取评分
                        </button>

                        <div id="evaluation_${index}"></div>
                    </div>
                `;

                questionsDiv.innerHTML += questionHtml;
            });
        } catch (error) {
            questionsDiv.innerHTML = `<div class="error">生成失败：${error.message}</div>`;
        } finally {
            generateBtn.disabled = false;
            generateBtn.innerText = "生成模拟面试题";
        }
    }

    async function evaluateAnswer(index) {
        const answer = document.getElementById("answer_" + index).value;
        const resume = document.getElementById("resume").value;
        const jobDescription = document.getElementById("job_description").value;
        const interviewType = document.getElementById("interview_type").value;
        const evaluationDiv = document.getElementById("evaluation_" + index);
        const evaluateBtn = document.getElementById("evaluate_btn_" + index);
        const question = currentQuestions[index].question;

        if (!answer.trim()) {
            alert("请先输入你的回答内容");
            return;
        }

        evaluateBtn.disabled = true;
        evaluateBtn.innerText = "AI 正在评分...";
        evaluationDiv.innerHTML = '<p class="loading">AI 正在分析你的回答，请稍等...</p>';

        try {
            const response = await fetch("/interviews/evaluate", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: question,
                    answer: answer,
                    job_description: jobDescription
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || "评分失败");
            }

            const data = await response.json();

            evaluationDiv.innerHTML = `
                <div class="result-box">
                    <p><strong>评分：</strong>${data.score} 分</p>
                    <p><strong>回答优点：</strong>${data.strengths}</p>
                    <p><strong>回答不足：</strong>${data.weaknesses}</p>
                    <p><strong>优化建议：</strong>${data.suggestions}</p>
                    <p><strong>参考回答：</strong>${data.reference_answer}</p>
                    <p><strong>保存状态：</strong><span id="save_status_${index}">正在保存历史记录...</span></p>
                </div>
            `;

            const saveResponse = await fetch("/history/save", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    resume: resume,
                    job_description: jobDescription,
                    interview_type: interviewType,
                    question: question,
                    answer: answer,
                    score: data.score,
                    strengths: data.strengths,
                    weaknesses: data.weaknesses,
                    suggestions: data.suggestions,
                    reference_answer: data.reference_answer
                })
            });

            if (!saveResponse.ok) {
                document.getElementById("save_status_" + index).innerText = "保存失败";
            } else {
                document.getElementById("save_status_" + index).innerText = "已自动保存";
                loadHistory();
            }

        } catch (error) {
            evaluationDiv.innerHTML = `<div class="error">评分失败：${error.message}</div>`;
        } finally {
            evaluateBtn.disabled = false;
            evaluateBtn.innerText = "提交回答并获取评分";
        }
    }

    async function loadHistory() {
        const historyDiv = document.getElementById("history");
        historyDiv.innerHTML = '<p class="loading">正在加载历史记录...</p>';

        try {
            const response = await fetch("/history/list");

            if (!response.ok) {
                throw new Error("历史记录加载失败");
            }

            const data = await response.json();

            if (data.length === 0) {
                historyDiv.innerHTML = '<p class="empty-tip">暂无历史记录。完成一次回答评分后，系统会自动保存记录。</p>';
                return;
            }

            historyDiv.innerHTML = "";

            data.forEach((item) => {
                const html = `
                    <div class="history-item">
                        <p class="history-time">记录时间：${item.created_at}</p>
                        <p><strong>面试类型：</strong>${item.interview_type}</p>
                        <p><strong>面试题：</strong>${item.question}</p>
                        <p><strong>我的回答：</strong>${item.answer}</p>
                        <p><strong>AI 评分：</strong>${item.score} 分</p>
                        <p><strong>优化建议：</strong>${item.suggestions}</p>
                    </div>
                `;

                historyDiv.innerHTML += html;
            });

        } catch (error) {
            historyDiv.innerHTML = `<div class="error">加载失败：${error.message}</div>`;
        }
    }
</script>
</body>
</html>
    """


@app.post(
    "/interviews/generate",
    response_model=List[InterviewQuestion],
    summary="生成模拟面试题",
    description="根据候选人简历、岗位 JD、面试类型和题目数量，生成针对性的模拟面试题。"
)
def generate_interview_questions(request: GenerateInterviewRequest):
    prompt = f"""
请你扮演一名资深中文技术面试官。

请根据候选人简历、岗位 JD 和面试类型，生成 {request.question_count} 道有针对性的模拟面试题。

要求：
1. 题目要结合候选人的简历和岗位 JD。
2. 题目类型可以包括：项目题、技术题、场景题、综合题、项目深挖题。
3. 每道题都要包含题目内容、题目类型、难度和参考考察点。
4. 难度只能从“简单”“中等”“较难”中选择。
5. 必须只输出 JSON 数组，不要输出 Markdown，不要输出解释文字。
6. JSON 字段名必须严格使用 question、question_type、difficulty、reference_points。

JSON 格式如下：
[
  {{
    "question": "面试题内容",
    "question_type": "题目类型",
    "difficulty": "难度",
    "reference_points": "参考考察点"
  }}
]

候选人简历：
{request.resume}

岗位 JD：
{request.job_description}

面试类型：
{request.interview_type}
"""

    content = call_llm(prompt)

    try:
        data = parse_json_from_llm(content)
        questions = [InterviewQuestion(**item) for item in data]
        return questions
    except Exception:
        raise HTTPException(
            status_code=500,
            detail=f"大模型返回格式解析失败，原始返回内容：{content}"
        )


@app.post(
    "/interviews/evaluate",
    response_model=AnswerEvaluation,
    summary="评估用户回答",
    description="根据面试题、用户回答和岗位 JD，对回答进行评分，并给出优点、不足、优化建议和参考回答。"
)
def evaluate_answer(request: EvaluateAnswerRequest):
    prompt = f"""
请你扮演一名资深中文技术面试官。

请根据面试题、候选人回答和岗位 JD，对候选人的回答进行评分和点评。

要求：
1. 分数范围是 0 到 100。
2. 评价要具体，不要空泛。
3. 需要指出回答优点。
4. 需要指出回答不足。
5. 需要给出可执行的优化建议。
6. 需要给出一份更好的参考回答。
7. 必须只输出 JSON 对象，不要输出 Markdown，不要输出解释文字。
8. JSON 字段名必须严格使用 score、strengths、weaknesses、suggestions、reference_answer。

JSON 格式如下：
{{
  "score": 82,
  "strengths": "回答优点",
  "weaknesses": "回答不足",
  "suggestions": "优化建议",
  "reference_answer": "参考回答"
}}

面试题：
{request.question}

候选人回答：
{request.answer}

岗位 JD：
{request.job_description}
"""

    content = call_llm(prompt)

    try:
        data = parse_json_from_llm(content)
        return AnswerEvaluation(**data)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail=f"大模型返回格式解析失败，原始返回内容：{content}"
        )
@app.post("/history/save", summary="保存面试历史记录")
def save_history(request: SaveHistoryRequest):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO interview_history (
            resume,
            job_description,
            interview_type,
            question,
            answer,
            score,
            strengths,
            weaknesses,
            suggestions,
            reference_answer,
            created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        request.resume,
        request.job_description,
        request.interview_type,
        request.question,
        request.answer,
        request.score,
        request.strengths,
        request.weaknesses,
        request.suggestions,
        request.reference_answer,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    return {
        "message": "历史记录保存成功"
    }
@app.get("/history/list", response_model=List[HistoryRecord], summary="查询面试历史记录")
def list_history():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            resume,
            job_description,
            interview_type,
            question,
            answer,
            score,
            strengths,
            weaknesses,
            suggestions,
            reference_answer,
            created_at
        FROM interview_history
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    history_list = []

    for row in rows:
        history_list.append(
            HistoryRecord(
                id=row[0],
                resume=row[1],
                job_description=row[2],
                interview_type=row[3],
                question=row[4],
                answer=row[5],
                score=row[6],
                strengths=row[7],
                weaknesses=row[8],
                suggestions=row[9],
                reference_answer=row[10],
                created_at=row[11]
            )
        )

    return history_list
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)