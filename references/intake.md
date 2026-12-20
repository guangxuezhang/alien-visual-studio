# 案例整理与读取
工作台与 Skill 共享本机 GuangWorkbench/library/alien 数据。只读设备不接触发布凭据。案例 ID 唯一，REF 为外部，OWN 为内部。无真实表现数据不得标验证。
主设备整理候选 JSON 时包含 id、title、tags、guide、status、sales（商品段开始的镜号整数）、stages（按顺序的 start 镜号与 title）、script（完整校验通过的 V4）、shots 和 lines。两种记录都使用 code、start、end、fields。fields 是去掉 V4 时间字段后按全角分隔符拆出的字符串数组。每镜可附 pic，对应横排起始、过程、结束三格 JPEG 的 SHA256。组图只供审核，不可作 H3 多图拼贴输入。视频仅作源材料，不能打包。标注剧情保留项与风险，保留时间和原镜序。
可用 python -X utf8 scripts/prepare.py 稿件.txt 元数据.json 截图目录 候选目录。元数据填写以上 id、title、tags、guide、status、sales、stages。截图按 M01.jpg 等命名，外部案例逐镜必需。先检查台词、截图和敏感信息。候选目录只供本地复核，只有主机可以发布。禁止向工作台输入主机写入凭据。
Windows 端用工作台的只读连接保存该仓库的 Contents 只读授权。脚本依赖 Python 3.10+，V4 校验使用 Node 18+。CLI 的 --sync 只拉取数据，不下载执行程序。
