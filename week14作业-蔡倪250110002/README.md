# 本地 AI 问答助手

## 1. 我的环境

- 操作系统：Windows（PowerShell）
- Python：3.12.x，使用 venv 创建独立环境 `.venv`
- 依赖：fastapi、uvicorn、httpx、requests
- 问答测试后端：Ollama，模型为 `qwen2.5:0.5b`
- 并发压测后端：`mock_llm.py`，单次固定等待约 0.8 秒

## 2. 环境配置

进入老师提供的 `week14-offline-kit` 目录。使用 64 位 Python 3.12 创建虚拟环境（若系统默认 Python 不是 3.12，请使用对应的 Python 3.12 可执行文件）。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install --no-index --find-links=.\wheels_win -r requirements.txt
.\.venv\Scripts\python.exe -c "import fastapi, uvicorn, httpx, requests; print('imports ok')"
```

无需激活虚拟环境，后续直接使用其中的 Python。

## 3. 启动方式

以下命令均在 `week14-offline-kit` 目录下运行。

### 启动上游（终端 1，二选一）

真实模型：安装工具包中的 `ollama/OllamaSetup.exe`，退出已运行的 Ollama 托盘程序，再执行：

```powershell
$env:OLLAMA_MODELS = (Join-Path (Get-Location) "models")
ollama serve
```

在另一个终端执行 `ollama list`，确认存在 `qwen2.5:0.5b`。

模拟后端：先停止 Ollama，释放 11434 端口，然后执行：

```powershell
.\.venv\Scripts\python.exe mock_llm.py
```

两种后端不能同时运行。终端 1 保持打开。

### 启动网关（终端 2）

```powershell
.\.venv\Scripts\python.exe -m uvicorn gateway:app --host 127.0.0.1 --port 8000
```

网关只监听本机地址，终端 2 保持打开。

## 4. 测试命令

在另一个 PowerShell 窗口执行上游测试（Ollama 或 Mock）：

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -ContentType "application/json" -Body '{"model":"qwen2.5:0.5b","prompt":"Hello","stream":false}'
```

本机健康检查：

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -Method Get
```

本机问答测试：

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/ask" -Method Post -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes('{"prompt":"用一句话解释什么是端口"}'))
```

也可以打开浏览器 `http://127.0.0.1:8000/docs`，展开 `POST /ask`，点击 Try it out，输入 `{"prompt":"用一句话解释什么是端口"}` 后点击 Execute。

实际问答测试使用 Ollama 的 qwen2.5:0.5b，返回 HTTP 200，响应包含 `answer`、`mode: async` 和 `cost_s: 2.19`。模型能够返回回答，内容准确性仍有限。本次接口测试截图见 `截图1.png`。

## 5. 10 并发压测对比

两轮均使用 Mock 后端，测试同一个 `POST /ask` 接口，每轮同时发送 10 个请求。第一轮将 `gateway.py` 中的 `MAX_CONCURRENCY` 设为 1，第二轮设为 4。每次修改并保存后，在终端 2 按 Ctrl+C，再重新执行网关启动命令。

两轮都在终端 3 执行同一条命令：

```powershell
.\.venv\Scripts\python.exe bench.py --url http://127.0.0.1:8000/ask --n 10
```

| 轮次 | MAX_CONCURRENCY | 成功数 | 平均单次耗时 (s) | 总耗时 (s) |
| --- | --- | --- | --- | --- |
| 第 1 轮 | 1 | 10/10 | 5.50 | 9.71 |
| 第 2 轮 | 4 | 10/10 | 2.77 | 3.97 |

两轮实际压测记录见 `截图2.png`。平均单次耗时下降约 49.64%，总耗时下降约 59.11%，两轮成功率均为 100%。并发上限为 1 时，请求需要逐个排队；上限改为 4 后，多个请求的等待时间可以重叠，因此总耗时明显缩短。这次实验使用的是固定等待的 Mock，并不代表真实模型的推理速度提高了相同比例。

## 6. 遇到的问题及解决过程

安装 Ollama 后，第一次执行 `ollama list` 时列表为空。退出原先运行的 Ollama 后，通过 `OLLAMA_MODELS` 指定工具包中的 `models` 目录，再执行 `ollama serve`，模型便能够被识别。

另外，PowerShell 无法识别 `curl.exe`，所以改用自带的 `Invoke-RestMethod` 测试上游，并通过浏览器的 Swagger 页面完成问答接口测试，不需要另外安装 curl。
