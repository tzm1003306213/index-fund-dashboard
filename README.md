# 指数基金综合分析看板

这是一个不需要云服务器的静态指数与基金分析页面：GitHub Actions 定时运行 Python，抓取蛋卷基金公开指数估值接口，生成 JSON/CSV；GitHub Pages 发布 `docs/index.html`。

当前默认跟踪：

- 沪深300（510300 / 159919）
- 中证500（510500 / 159922）
- 创业板指（159915）
- 纳斯达克100（513100 / 159501 / 159659 / 159696）
- 标普500（513500 / 159655）
- 恒生科技（513180 / 159742）

当前版本先显示指数 PE、PB、历史分位、股息率、估值状态和数据日期；后续基金模块将增加 ETF、LOF 与场外指数基金的费率、规模、净值收益率、场内价格收益率、年化收益率和跟踪误差。历史数据会保存在 `docs/data/history.csv`，重复运行不会重复写入同一指数同一天的记录。

页面中的“估值资源入口”会集中链接其他公开估值看板、蛋卷基金、理杏仁和乐咕乐咕。银行螺丝钉（微信小程序）和韭圈儿（App）目前没有确认到可公开、稳定且允许第三方自动抓取的接口，因此页面提供搜索名称和本地 CSV/JSON 导入预览；导入文件只保存在当前浏览器的 localStorage，不会上传到 GitHub。

## 你需要亲自处理的事项

1. **准备 GitHub 账号。** 如果还没有，请在 <https://github.com/> 注册并登录。
2. **新建一个仓库。** 建议仓库名使用 `index-fund-dashboard`，建议选择 Public。Public 仓库最省事，也便于使用免费的 GitHub Pages。
3. **上传本项目内容。** 把本文件夹中的所有内容上传到仓库根目录，确保仓库根目录能看到 `update_data.py`、`docs` 和 `.github`。不要只上传外层文件夹本身。
4. **开启 Pages。** 在仓库中打开 `Settings → Pages`，在 `Build and deployment` 里选择 `Deploy from a branch`，Branch 选 `main`，目录选 `/docs`，保存。
5. **允许 Actions 写回数据。** 打开 `Settings → Actions → General → Workflow permissions`，选择 `Read and write permissions` 并保存。这个设置只用于让定时任务提交新的 JSON/CSV 文件。
6. **手动运行第一次更新。** 打开仓库的 `Actions`，选择 `Update index and fund data`，点击 `Run workflow`。看到绿色成功后，检查 `docs/data/latest.json` 是否有新提交。
7. **打开页面。** 地址通常是 `https://你的用户名.github.io/仓库名/`。第一次部署可能需要几十秒到几分钟。
8. **确认定时更新。** 工作日北京时间约 19:30 自动运行；GitHub 的定时任务可能有几分钟延迟。想改成每周更新时，编辑 `.github/workflows/update.yml` 的 `cron`。

主页面地址：`https://你的用户名.github.io/index-fund-dashboard/`；资源入口地址：在主页面点击“估值资源入口”，或直接访问 `resources.html`。

## 本地测试（可选）

直接双击 HTML 可能会被浏览器的本地文件权限拦截。需要测试时，在项目目录运行：

```bash
python -m http.server 8000 --directory docs
```

然后访问 <http://127.0.0.1:8000/>。这只是本地测试，不是部署所需的服务器。

## 后续基金模块的字段建议

基金记录建议至少包含：`fund_code`（基金代码）、`fund_name`、`fund_type`（ETF/LOF/场外指数基金）、`index_code`、`management_fee`、`custody_fee`、`total_expense_ratio`、`aum`、`return_1y`、`return_3y_annualized`、`return_5y_annualized`、`tracking_difference`、`premium_discount` 和各自的数据日期。场内价格收益率与基金净值收益率应分开展示。

## 修改跟踪指数

编辑 `update_data.py` 的 `WATCHLIST`，增加蛋卷接口返回的 `index_code`。例如：

```python
{"code": "SH000016", "name": "上证50", "etfs": "510050", "market": "A股"},
```

修改后提交到 GitHub，下一次 Actions 运行就会生效。

## 数据口径和限制

- 数据来自蛋卷基金公开指数估值接口；页面显示的是指数估值，不是国内 ETF 的场内价格或溢价。
- PE/PB 分位按接口提供的历史序列计算，当前版本使用全部可用历史数据；不同指数的起始日期可能不同。
- ETF、LOF 与场外指数基金的净值、场内价格、费率、规模和跟踪误差需要单独建字段，不能与指数估值混成同一列，不能用纳斯达克100的 PE 分位代替。
- GitHub Actions 的定时任务不保证精确到分钟；如果接口临时不可用，页面会保留上一次成功的数据，并在工作流日志中显示错误。
- 这只是估值观察工具，不构成投资建议。




