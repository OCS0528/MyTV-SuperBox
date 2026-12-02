# OKTV / TVBox 电视端部署

此适配器将现有 docs/vod.json 转换成 TVBox type:1 CMS JSON API，不代理视频、不执行 Spider 插件。只使用已批准的公开授权目录；逐片核实权利与地区限制。

## 免费 Cloudflare Workers 部署
1. 登录 https://dash.cloudflare.com/ ，进入 Workers & Pages，创建 Worker。
2. 打开代码编辑器，将 worker.mjs 的完整代码粘贴进去，部署。
3. 打开 Worker 显示的实际 HTTPS 域名的 /health，确认返回 JSON。
4. 打开同域名的 /api.php/provide/vod/?ac=detail&pg=1，确认 list 非空。
5. 在 OKTV 的点播配置（不是直播输入框）填入同域名 /config.json。支持 type:1 的 TVBox 客户端才可使用。若只支持多仓或其他格式，请先测试客户端。
6. 搜索一部公开授权影片并实际播放，确认电视兼容性。

现有 GitHub Actions 每6小时计划刷新目录；失败保留上次成功目录。Worker 每次请求读取目录，允许约5分钟缓存及 GitHub CDN 延迟。电视端配置是否自动重新加载取决于 App；片库搜索无需重新输入配置。
目前不提供自动播放故障切换、不保证每个链接可播放。部署需由 Cloudflare 账户持有人完成；没有该账户的部署凭据。
