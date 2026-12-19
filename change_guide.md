# 如何新增或改动仓库 

不用手动修改 `README.md`。这个仓库的规则是：**`README.md` 完全由 `.github/scripts/build_profile.py` 生成**；如果手动修改，下次脚本运行时这些改动会被覆盖。所有新增或调整都应修改脚本配置，然后由 GitHub Actions 自动重新生成 `README.md` 和徽章资源。

### 一、新增一个仓库

请按以下顺序操作（整个过程只需修改 `.github/scripts/build_profile.py`）：

**1. 先把新仓库设为公开，并填好 About**
- 新仓库必须是**公开仓库**，并且名称要写准确；GitHub 的仓库名区分大小写。
- Description、语言和 Stars 都会自动从 GitHub 读取，不需要在脚本里填写这些文字。
- 请先在 GitHub 仓库页点击右上角的 **About** 齿轮，写好描述。

**2. 在脚本中补充四处配置**

```python
# 1) 放进哪个分区（顺序就是展示顺序，同一分区内每 2 个一行）
SECTIONS = [
    ("Active repo", ["CaliEdu", "ticket-request", "my-website", "新仓库名"]),
    ...
]

# 2) 仓库名 → 徽章文件名前缀（必填；不填会 KeyError）
SLUGS = {
    ...
    "新仓库名": "newrepo",
}

# 3) 有截图时才加，值为 [浅色文件, 深色文件]
SHOTS = {
    ...
    "新仓库名": ("newrepo-light.jpg", "newrepo-dark.jpg"),
}

# 4) 如果语言不在 LANG_COLORS 里，补一个十六进制颜色，否则圆点会变灰色
LANG_COLORS = {
    ...
    "Ruby": "#701516",
}
```

**3. 放置截图（可选）**
- 截图可以放在 `assets/shots/<slug>-light.jpg` 和 `assets/shots/<slug>-dark.jpg`。两套图片都要准备；代码会按浅色、深色成对引用，并通过 `<picture>` 自动切换。
- 推荐规格与现有卡片一致：三张屏幕截图横向拼接成一张图片，**1200×480（2.5:1）**，裁掉状态栏、无间隙满幅，jpg 压缩到约 60–80KB。手机截图如需重新拼接，我可以帮你用 ffmpeg 处理。
- 不放置截图就不写 `SHOTS` 条目，卡片为纯文字。

**4. 本地验证 → 提交推送**
```bash
python "D:/Projects/Github Forked repo/voya-rina/.github/scripts/build_profile.py"
```
- 运行时会联网读取 GitHub。如果偶尔出现 API 504，重试即可；`.gitignore` 已经忽略了 `__pycache__`，不会再次误提交 pyc。  
- 然后：
```bash
cd "D:/Projects/Github Forked repo/voya-rina"
git add -A
git -c user.name="Voyarina" -c user.email="Voyarina@qq.com" commit -m "feat: add <repo> to profile"
git push
```
- 推送会自动触发 Actions，因为它监测 `build_profile.py` 和 `assets/shots/**` 的改动。不想等的话，手动运行 **Actions → Update profile cards → Run workflow**。

---

### 二、其他常见变动对应的操作位置

| 想改什么 | 操作方式 |
|---|---|
| 仓库简介 | 在 GitHub 仓库页修改 **About description**，无需改代码；每天 08:37 或手动触发后，卡片描述会自动更新 |
| 添加或删除分区，或调整仓库顺序 | 修改 `SECTIONS`；顺序就是页面展示顺序 |
| 删除仓库 | 从 `SECTIONS` 移除该仓库名；再手动删除 `assets/badges/<slug>-*.svg`，脚本不会自动清理旧徽章；`SLUGS`、`SHOTS` 中的对应条目留或删都可以 |
| 调整排序细节 | 同分区内每 2 个仓库自动成一行；卡片总数是奇数时，最后一张左对齐 |
| 更改截图 | 替换 `assets/shots/` 中的浅色、深色文件，然后提交推送；Actions 会因 `assets/shots/**` 变动自动运行 |
| 调整行内元素间距（标题、描述、徽章之间） | 修改 `GAP_HEIGHT`（当前 34px），然后重新生成 |
| 调整卡片宽度 | 修改 `CARD_TD_WIDTH`（当前 408，两张并排需要内容列宽度 ≥ 约 840px） |
| 修改徽章颜色或新增徽章类型 | 修改 `BADGE_COLORS`；统计项需要修改 `collect()` 中的 `stats` 列表 |
| Fork 仓库 | 不需要额外配置。脚本会自动读取 fork 关系，并改为显示：**commits（你的提交）、PRs（向上游提交的合并请求）、upstream ★** |
| 修改头像、昵称、bio、Pinned | 这些在 GitHub 个人资料设置里修改；当前卡片不依赖 Pinned，脚本按 `SECTIONS` 中列表渲染 |
| 修改 Action 运行时间 | 修改 `.github/workflows/update-cards.yml` 中的 `cron: "37 0 * * *"`（UTC；对应北京时间 08:37） |

### 三、需要留意的地方
1. **新增 Fork 仓库时会出现的汇总现象**：PR 数量来自上游仓库的搜索 `author:Voya-rina`，提交数按你的邮箱或用户名统计，并受每分支前 100 条提交限制；普通自研仓库按默认分支的总提交数统计。
2. **不要直接修改 `README.md`**；如果要调整版式，请修改脚本中的模板。提交修改后的脚本或截图后，会触发自动更新。
3. 如果 Actions 没有自动提交，请检查 **Settings → Actions → General → Workflow permissions** 是否为 **Read and write permissions**（之前给过步骤，如果尚未设置，推送后请确认一次）。
4. 手动修改仓库描述或 star 变动后，不必立即等待次日 08:37 的定时任务；可以在 Actions 页手动点一次 **Run workflow**，然后查看日志是否显示「更新：README.md, assets/...」以及 bot 提交。