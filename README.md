# 王晨 · 个人主页

[English](README_EN.md)

基于 Jekyll 构建的个人主页，双站部署：**Cloudflare Pages 为主站**，GitHub Pages 保留作备用入口与回滚退路。

🔗 主站：**[chenchen913.pages.dev](https://chenchen913.pages.dev)**
🔗 备用：**[chenchen913.github.io](https://chenchen913.github.io)**

## 技术栈

- Jekyll 静态站点生成
- Cloudflare Pages（主站）+ GitHub Pages（备用）双站部署
- GitHub Actions 按域名分别构建和校验，两个发布任务独立执行
- 中英文双语独立页面
- 响应式设计（PC / 平板 / 手机）

## 目录结构

```
├── _config.yml          # Jekyll 全局配置（url、collections、exclude 等）
├── _config.cloudflare.yml # Cloudflare 专用覆盖：url 指向 pages.dev，并在此 include _headers
├── _headers             # Cloudflare Pages 响应头；只在 _config.cloudflare.yml 的 include 里
│                        # （不能放进 _config.yml，否则 github.io/_headers 会变成可下载的明文）
├── _data/               # 站点数据（改内容主要在这里）
│   ├── personal.yml     #   姓名、简介、页脚日期等
│   ├── education.yml    #   教育经历
│   ├── experience.yml   #   工作经历
│   ├── skills.yml       #   技能清单
│   ├── social.yml       #   邮箱、GitHub 等社交链接
│   └── navigation.yml   #   导航栏文案
├── _layouts/
│   ├── default.html     # 主页布局（index.html / en.html 共用）
│   └── detail.html      # 详情页布局（项目 / 论文）
├── _projects/           # 项目详情页（Markdown，中英文用 <!-- PAGE_ENGLISH_SPLIT_2026 --> 分隔）
├── _publications/       # 论文详情页（同上）
├── docs/                # 内部文档（不发布），详见 docs/README.md
│   ├── acceptance-*.md  #   迁移验收记录与决策依据
│   ├── history/         #   历次审核结论、已完成的历史实施计划
│   ├── reference/       #   通用参考资料（如 Cloudflare 迁移方法论）
│   └── push-via-api.py  #   本机 git 推不上去时的 Git Data API 兜底脚本
├── CONTENT-GUIDE.md     # 内容维护指南（不发布）
├── DEPLOY.md            # 部署与维护指南（不发布）
├── TROUBLESHOOTING.md   # 排障手册（不发布）
├── assets/              # 头像、PDF 文件、PDF 查看器、自托管前端库（vendor/）、og-image.png、favicon
├── index.html           # 中文主页入口
├── en.html              # 英文主页入口
├── 404.html             # 404 页面
├── index_empty.html     # 主页暂时关闭提示页（不发布）
├── portfolio-single-file.html  # 单文件离线备案页（不发布，同步由 check_portfolio_sync.py 校验）
├── style.css / script.js # 全站样式与交互脚本
├── update-date.py       # 同步主页与备案页的中英文日期、顶部日期和同步标记
├── check_portfolio_sync.py     # 校验单文件备案页与数据内容级同步
├── generate_assets.py   # 生成 og 分享图与 PNG favicon（Pillow）
├── backup.ps1           # 本地备份脚本（保留最近 N 份）
├── robots.txt           # 搜索引擎爬虫规则
├── LICENSE              # 开源许可
├── Gemfile / Gemfile.lock / .ruby-version  # Ruby 依赖
├── requirements-ci.txt  # CI Python 依赖（固定版本 + 哈希校验）
├── .editorconfig / .gitattributes / .gitignore  # 编辑器/换行/忽略规则
└── .github/workflows/   # GitHub Actions 自动部署配置
```

> `DEPLOY.md`、`TROUBLESHOOTING.md`、`CONTENT-GUIDE.md` 等为内部文档，已在
> `_config.yml` 的 `exclude` 中排除，不会发布到线上。`backups/` 为本地历史
> 快照，已加入 `.gitignore` 不入库。
>
> `portfolio-single-file.html` 是受维护的单文件备案页（线上站点不可用时的
> 离线查看版本），同样被 exclude 不发布，请勿删除。

## 本地预览

需要 Ruby 3.3（见 `.ruby-version`）：

```bash
bundle install
bundle exec jekyll serve
# 浏览器打开 http://127.0.0.1:4000
```

若不方便装 Ruby，也可以直接推送到 GitHub，由 Actions 构建后在线查看。

## 修改流程

使用 Python 3.13 虚拟环境。首次安装依赖后，根据修改类型选择命令。

```bash
python -m pip install --require-hashes -r requirements-ci.txt
# 内容更新，刷新日期并生成离线版
python update-date.py
# 只调整模板、样式、脚本、头像或导航时，保留原日期
python check_portfolio_sync.py --write
# 推送前只读验证
python check_portfolio_sync.py
python docs/test_quality.py
```

修改 `_data/`、`_projects/` 或 `_publications/` 的内容时同步维护两种语言。请将生成的 `portfolio-single-file.html` 一并提交。详细步骤见[内容指南](CONTENT-GUIDE.md)。

PR、`codex/**` 工作分支和周检执行只读验证。推送 main 或在 main 手动勾选发布时，验证成功后分别发布 [Cloudflare Pages](https://chenchen913.pages.dev/) 与 [GitHub Pages](https://chenchen913.github.io/)。两个域名、英文路径（`/en` 与 `/en.html`）和部分时间戳不同。按各自最终地址、关键资源和正文检查，详见[发布说明](DEPLOY.md)与[规格](docs/SPEC-site-quality.md)。

## 许可证

代码部分采用 [MIT License](LICENSE)；个人信息、文字内容、图片与 PDF 文档保留所有权利。
