# 退费算得清 · RefundLens

第 13 组 · 面向考研保过班的签约前自查工具。比较销售承诺与合同限制，分别展示触发不退条款、满足退费条件时的金额，并整理出签约前可向课程顾问核实的三个问题。无需登录，不用模型密钥。

[**打开在线 Demo**](https://zq666-d.github.io/RefundLens/) · [查看部署状态](https://github.com/ZQ666-d/RefundLens/actions/workflows/pages.yml)

![首页演示](samples/home.png)

## 用一分钟演示

1. 首页点 **查看示例报告**。示例为虚构数据：实付 12,800 元，资料费 1,200 元、服务费 2,800 元，满足条件时可退 8,800 元；若出勤率低于 85% 或逾期申请，按示例条款可能退 0 元。
2. 展开「“全退”可能另有条件」，对比销售原话和书面条款。每项列出材料摘录、通俗解释、法规参考和建议提问。
3. 点 **查看提问清单**，可复制问题发给课程顾问、保存长图或分享摘要。顾问答复及建议回应为模拟对话，不是实际聊天记录。打印报告时可在系统打印窗口选择保存为 PDF。
4. 想展示现场识别：回到首页，点“开始自查”，把随附的虚构演示合同图片或 PDF 放入“退费条款页”。核对第一行总价和两项扣费后确认，系统能从同页提取总价，不必重复上传。仅填入聊天承诺时不会凭空预估金额。

页面切换、材料保存、风险展开和弹窗带有短过渡。若系统开启了“减少动态效果”，页面会直接展示内容。

## 在此电脑上运行

- 用 PyCharm 打开项目，运行 `app.py`，或在 Windows 双击 `启动退费算得清.cmd`。已有项目虚拟环境时，入口会自动使用它。
- 默认地址 `http://127.0.0.1:8613/`。若已经运行则打开现有页面。服务只监听本机，不是可转发的公网链接。停止新启动的服务可在对应终端按 Ctrl+C。
- 换电脑后用 Python 3.12 建立环境。Windows 启动脚本可完成依赖安装。手动运行方式：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

本机端使用 RapidOCR + ONNX Runtime 识别 PNG、JPG、WebP 和 BMP，PDFium 优先读取 PDF 文字，无文字页转为图片识别。不调用云端模型。单文件最多 16 MB，本机最多 32 页 PDF；可选关键页或直接粘贴文字。图片、原始 PDF 不写入项目。剪贴板、下载的长图及打印件请自行保管，不要把真实合同加入仓库。

## 发布 GitHub Pages 演示

随附的是完整源码，不是要上传的单个 ZIP 文件。推荐使用 GitHub Desktop、PyCharm 的 GitHub 功能或 Git 推送，避免漏掉隐藏的 `.github` 文件夹。

1. 新建一个空 GitHub 仓库（例如 `RefundLens`）。先确认仓库及网站的公开范围符合你的意愿。将本项目**根目录中的源码**推送到 `main`，不要上传 `.venv`、`.idea` 或任何真实用户材料。若使用源码压缩包，先解压，仓库首页应直接看到 `README.md`、`app.py`、`web` 和 `.github`，不能多套一层文件夹。
2. 仓库进入 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。无需另外套用模板。
3. 进入 **Actions → Test and publish RefundLens → Run workflow**，选择 `main` 运行。若第一次推送时尚未启用 Pages，配置后重新运行。工作流先跑测试，再构建静态网页；成功后在 `deploy` 或 Settings → Pages 复制真实网址。后续推送至 `main` 将自动重新发布。
4. 发布后在手机无痕窗口打开网址，先点示例，再粘贴一段自行编写的条款，确认可以试算。不要把本机地址当成演示网址。

[GitHub 官方发布源设置](https://docs.github.com/zh/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

### GitHub 版如何运行

示例报告在构建时由相同的 Python 规则生成，首次点击示例不需要加载识别模型。自行输入或调整金额时，浏览器按需加载 Pyodide 执行 `engine.py`；图片通过 Tesseract.js 中文模型处理，PDF 使用 PDF.js 和扫描页识别。首次处理图片需要下载较大的模型，路演前请预热。静态站点不需要后台服务器或 API Key。网页端每份 PDF 最多 12 页。选中文件后在浏览器中处理，不将原件上传到 GitHub；访问公共网页本身仍会请求静态资源。

在开发机按同样流程构建（Python 3.12 + Node.js 24）：

```text
python -m unittest discover -s tests -v
npm ci --ignore-scripts --omit=optional --no-audit --no-fund
python build_pages.py
python -m http.server 8725 --bind 127.0.0.1 --directory site
```

浏览 `http://127.0.0.1:8725/`。不要双击静态 HTML 代替 HTTP 服务，也不要把整个项目目录当作静态网站发布。组件声明见 `notices`。

## 功能范围与核对方法

- 19 组书面条款线索 + 1 组销售承诺对照；红色为重点核对，黄色为建议问清。不是对违法性或条款效力的认定。
- 以分存储，支持明确的全退、固定退还、单一比例、固定项目扣费。资料费不退不等于学费全部不退。遇到分段、多个基数、已用课时或金额不一致，应核对原合同；可填实付金额及**退还比例**或确认后的**总扣款**进行独立情景试算。手动假设不覆盖原文中的不退条件。
- 给出的区间是已知支付金额的理论边界，并非对实际到账的预测。进度条显示已提供的材料项数；完整度同时考虑材料和试算公式是否齐备，不代表识别准确率或退款成功率。文字识别和关键词规则可能漏读、误读，尤其要核对数字、时间、否定词和附件。请勿据此作出唯一的签约或维权决定。
- 法条卡只作线索，参考《民法典》第 496、497、498、585 条及《消费者权益保护法》第 26 条；应结合完整合同、交易事实和适用范围判断。公开文本：[最高人民法院](https://www.court.gov.cn/zixun/xiangqing/233181.html) · [国家法律法规数据库](https://flk.npc.gov.cn/)。

## 开发索引

| 文件 | 职责 |
|---|---|
| `app.py` / `reader.py` | 本地网页入口、图片和 PDF 文字提取 |
| `engine.py` / `tests/test_engine.py` | 风险规则、金额计算、缺页处理与自动测试 |
| `web/` | 四屏交互、原创插图、复制、分享与长图导出 |
| `example.json` | 虚构的演示数据，静态构建时生成示例报告 |
| `build_pages.py` / `.github/workflows/pages.yml` | 构建与发布 GitHub Pages |
