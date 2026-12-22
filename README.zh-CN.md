# SEC Filing Tracker

[English](README.md) | 简体中文

一个跟踪持仓股票 SEC 文件的后端。它用 Claude 为每份新的 10-K、10-Q 和 8-K 写摘要，然后把摘要里的关键数字和 SEC 官方的 XBRL 数据逐个核对。

大模型能把一百页的文件压缩成五句话，但它也可能抄错数字或者弄混期间。在这个项目里，模型只负责读文字。另一段独立的代码把每个数字和 SEC 的结构化数据比较并打上标记，所以错误的数字会被标出来，而不是被直接相信。

![页面：左侧是信息流，右侧是一份带核对状态的 10-Q 摘要](docs/dashboard.jpg)

## 使用场景

投资者会遇到的三种情况，以及页面上对应显示的内容。

### 1. 公司发布财报

在信息流里打开一份 10-Q。

- 摘要有三到五句话。每句话下面是文件里支持它的原文引用。点击 **Original on SEC.gov**，在原文里搜索这段引用，就能看到出处。
- 标题下的 **Key figures** 直接显示核对状态。
- 底部的 **Number checks** 把每个数字和官方数字并排列出：

  | 指标 | 期间 | 摘要中的数字 | SEC 官方数字 | 结果 |
  |---|---|--:|--:|---|
  | 营收 | 截至 2026-10-25 的 3 个月 | $115,800M | $115,844M | Verified |
  | 毛利率 | 截至 2026-10-25 的 3 个月 | 74.8% | 74.82% | Verified |

然后打开同一季度的财报新闻稿。公司会以 8-K（Item 2.02）的形式发布它，比 10-Q 早几天到几周。这时 SEC 还没有这个季度的结构化数据，所以数字标为 **Pending**。等 10-Q 提交之后，下一次运行会用它来核对这些数字。

### 2. 公司提交临时的 8-K

打开一份报告高管变动的 8-K（Item 5.02）。

- Claude 给每份文件分类，把重要性评为 high、medium 或 low，并给出一句理由。
- 摘要引用原文说明谁离任、何时离任。
- 低重要性的文件（例如例行的股东大会投票结果）只分类，不写摘要，以此控制成本。

### 3. 每日摘要

**Daily digest** 标签页列出某一天被评为 high 的文件。没有重要文件的日子，这一页是空的。

## 数字是怎么核对的

| 结果 | 含义 |
|---|---|
| Verified | 数字与 SEC 的 XBRL 记录在同一指标、同一期间上一致。考虑到四舍五入，金额允许相差 1%，百分比允许相差 0.06 个百分点。 |
| Mismatch | 存在官方记录，但数字超出了上述容差。 |
| Pending | 还没有官方记录，而且公司此后还没有提交 10-Q 或 10-K。之后每次运行都会重新核对。 |
| Not verifiable | SEC 没有对应的记录。例如第四季度的单季数字：公司在 10-K 里报告的是全年，不单独报告第四季度。 |

核对覆盖营收、毛利、毛利率、营业利润和净利润。摘要里的其他数字（例如分部营收、每股数据、增长率）会被抽取出来，并计为未覆盖。

## 工作原理

```mermaid
flowchart LR
    SEC["SEC EDGAR"] --> P["polling.py<br/>发现新文件"]
    P --> F["filing.py<br/>下载并解析"]
    F --> L["process.py, llm.py<br/>分类、摘要、<br/>抽取数字"]
    L --> C["check.py<br/>与 XBRL 比对"]
    C --> DB[("SQLite")]
    DB --> A["api.py<br/>FastAPI"]
    A --> D["dashboard.py<br/>Streamlit"]
```

- **数据。** 全部来自 SEC EDGAR 的四个公开接口：股票代码表、每家公司的文件列表、文件原文、XBRL 公司数据。不依赖任何行情数据供应商。
- **大模型。** Claude 对每份文件调用三次，每次都输出结构化的 JSON：分类并评定重要性；写摘要，每句话附一段引用；从摘要里抽取数字。
- **核对。** 纯 Python 代码，不调用模型。
- **API。** 六个 REST 接口，覆盖持仓、信息流、单份文件及其核对结果、每日摘要。
- **页面。** 一个 Streamlit 页面，只调用 API，不直接读数据库。

## 本地运行

开发环境是 Python 3.12。需要一个 Anthropic API key。

```bash
pip install requests beautifulsoup4 python-dotenv anthropic fastapi uvicorn streamlit
```

在项目文件夹里创建 `.env` 文件：

```
ANTHROPIC_API_KEY=your-key
SEC_HEADER=Your Name your-email@example.com
```

SEC 要求每个客户端在 User-Agent 请求头里用姓名和邮箱标明身份。`SEC_HEADER` 的内容会作为这个请求头发送。

在两个终端里分别启动 API 和页面：

```bash
uvicorn api:app
```

```bash
streamlit run dashboard.py
```

在 **Holdings** 标签页添加股票代码，然后运行处理流程：

```bash
python polling.py
python process.py
python check.py
```

`polling.py` 发现新文件；`process.py` 每次运行把最多 20 份未处理的文件交给 Claude；`check.py` 把所有抽取出的数字重新核对一遍。刷新页面就能看到结果。

## 进度

已完成：抓取并存储文件、解析、分类和摘要、数字核对（包括新闻稿的 Pending 状态）、REST API、页面。

接下来：

- 评测：重要性判断与人工标注相比的准确率；故意改错数字时的检出率；引用能在原文中找到的比例；按表单类型统计的核对覆盖率；每份文件的成本。
- 定时运行，这样就不需要手动启动流程的三个步骤。

## 免责声明

摘要由 AI 模型生成，可能有错误。本项目仅用于学习，不构成投资建议。依据这里的任何内容做决定之前，请阅读文件原文。
